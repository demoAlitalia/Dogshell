#include "relay.h"
#include "crypto.h"
#include <stdlib.h>
#include <string.h>
#include <stdio.h>

#ifdef _WIN32
#include <winsock2.h>
#include <ws2tcpip.h>
#pragma comment(lib, "ws2_32.lib")
#else
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <unistd.h>
#include <netdb.h>
#endif

/* WebSocket opcodes */
#define WS_OPCODE_TEXT   0x01
#define WS_OPCODE_BINARY 0x02
#define WS_OPCODE_CLOSE  0x08
#define WS_OPCODE_PING   0x09
#define WS_OPCODE_PONG   0x0A

/* Relay state */
typedef struct {
    int sock;
    char relay_url[256];
    uint8_t my_id[16];
    bool connected;
    RelayMsgCallback callback;
    void *user_data;
} RelayState;

static RelayState g_relay = {0};

/* Simple WebSocket frame parser (minimal implementation) */
static int ws_send_frame(int fd, uint8_t opcode, const uint8_t *data, size_t len)
{
    uint8_t header[14];
    int hdr_len = 2;

    header[0] = 0x80 | opcode;  /* FIN + opcode */

    if (len < 126) {
        header[1] = (uint8_t)len;
    } else if (len < 65536) {
        header[1] = 126;
        header[2] = (len >> 8) & 0xFF;
        header[3] = len & 0xFF;
        hdr_len = 4;
    } else {
        header[1] = 127;
        for (int i = 0; i < 8; i++) {
            header[2 + i] = (len >> (56 - 8 * i)) & 0xFF;
        }
        hdr_len = 10;
    }

    send(fd, (const char*)header, hdr_len, 0);
    if (len > 0) {
        send(fd, (const char*)data, len, 0);
    }
    return 0;
}

static int ws_recv_frame(int fd, uint8_t *opcode, uint8_t *data, size_t *len)
{
    uint8_t header[14];
    int n = recv(fd, (char*)header, 2, 0);
    if (n <= 0) return -1;

    *opcode = header[0] & 0x0F;
    uint64_t payload_len = header[1] & 0x7F;
    int hdr_bytes = 2;

    if (payload_len == 126) {
        recv(fd, (char*)header + 2, 2, 0);
        payload_len = ((uint16_t)header[2] << 8) | header[3];
        hdr_bytes = 4;
    } else if (payload_len == 127) {
        recv(fd, (char*)header + 2, 8, 0);
        payload_len = 0;
        for (int i = 0; i < 8; i++) {
            payload_len = (payload_len << 8) | header[2 + i];
        }
        hdr_bytes = 10;
    }

    /* Check for mask (server->client should not be masked) */
    int masked = (header[1] & 0x80) != 0;
    uint8_t mask[4];
    if (masked) {
        recv(fd, (char*)mask, 4, 0);
    }

    *len = (size_t)payload_len;
    if (payload_len > 0 && data) {
        size_t received = 0;
        while (received < payload_len) {
            n = recv(fd, (char*)data + received, payload_len - received, 0);
            if (n <= 0) return -1;
            received += n;
        }
        if (masked) {
            for (size_t i = 0; i < payload_len; i++) {
                data[i] ^= mask[i % 4];
            }
        }
    }

    return 0;
}

int relay_init(const char *relay_url, const uint8_t my_id[16])
{
    memset(&g_relay, 0, sizeof(g_relay));
    strncpy(g_relay.relay_url, relay_url, sizeof(g_relay.relay_url) - 1);
    memcpy(g_relay.my_id, my_id, 16);

    /* Parse URL (simplified: host:port) */
    char host[128];
    uint16_t port = 80;
    if (sscanf(relay_url, "%127[^:]:%hu", host, &port) < 1) {
        return -1;
    }

    /* Create socket */
    g_relay.sock = socket(AF_INET, SOCK_STREAM, 0);
    if (g_relay.sock < 0) return -1;

    /* Resolve host */
    struct hostent *he = gethostbyname(host);
    if (!he) {
#ifdef _WIN32
        closesocket(g_relay.sock);
#else
        close(g_relay.sock);
#endif
        return -1;
    }

    struct sockaddr_in addr;
    memset(&addr, 0, sizeof(addr));
    addr.sin_family = AF_INET;
    addr.sin_port = htons(port);
    memcpy(&addr.sin_addr, he->h_addr, he->h_length);

    /* Connect */
    if (connect(g_relay.sock, (struct sockaddr*)&addr, sizeof(addr)) < 0) {
#ifdef _WIN32
        closesocket(g_relay.sock);
#else
        close(g_relay.sock);
#endif
        return -1;
    }

    /* Send WebSocket handshake */
    char handshake[512];
    snprintf(handshake, sizeof(handshake),
        "GET / HTTP/1.1\r\n"
        "Host: %s:%hu\r\n"
        "Upgrade: websocket\r\n"
        "Connection: Upgrade\r\n"
        "Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\n"
        "Sec-WebSocket-Version: 13\r\n\r\n",
        host, port);

    send(g_relay.sock, handshake, strlen(handshake), 0);

    /* Receive handshake response */
    char resp[512];
    int n = recv(g_relay.sock, resp, sizeof(resp) - 1, 0);
    if (n <= 0) {
#ifdef _WIN32
        closesocket(g_relay.sock);
#else
        close(g_relay.sock);
#endif
        return -1;
    }
    resp[n] = '\0';

    /* Check for 101 Switching Protocols */
    if (strstr(resp, "101") == NULL) {
#ifdef _WIN32
        closesocket(g_relay.sock);
#else
        close(g_relay.sock);
#endif
        return -1;
    }

    g_relay.connected = true;

    /* Register with relay */
    uint8_t reg_msg[17];
    reg_msg[0] = 0x01;  /* Register command */
    memcpy(reg_msg + 1, my_id, 16);
    ws_send_frame(g_relay.sock, WS_OPCODE_BINARY, reg_msg, 17);

    return 0;
}

void relay_set_callback(RelayMsgCallback cb, void *user_data)
{
    g_relay.callback = cb;
    g_relay.user_data = user_data;
}

int relay_send(const uint8_t to_id[16], const uint8_t *data, size_t data_len)
{
    if (!g_relay.connected) return -1;

    /* Build relay message: [to_id(16)][data] */
    size_t msg_len = 16 + data_len;
    uint8_t *msg = malloc(msg_len);
    if (!msg) return -1;

    memcpy(msg, to_id, 16);
    memcpy(msg + 16, data, data_len);

    ws_send_frame(g_relay.sock, WS_OPCODE_BINARY, msg, msg_len);
    free(msg);
    return 0;
}

void relay_run(void)
{
    if (!g_relay.connected) return;

    uint8_t opcode;
    uint8_t buf[65536];
    size_t len;

    if (ws_recv_frame(g_relay.sock, &opcode, buf, &len) < 0) {
        g_relay.connected = false;
        return;
    }

    switch (opcode) {
        case WS_OPCODE_BINARY:
            if (len > 16 && g_relay.callback) {
                uint8_t from_id[16];
                memcpy(from_id, buf, 16);
                g_relay.callback(from_id, buf + 16, len - 16, g_relay.user_data);
            }
            break;
        case WS_OPCODE_PING:
            ws_send_frame(g_relay.sock, WS_OPCODE_PONG, NULL, 0);
            break;
        case WS_OPCODE_CLOSE:
            g_relay.connected = false;
            break;
    }
}

void relay_disconnect(void)
{
    if (g_relay.connected) {
        ws_send_frame(g_relay.sock, WS_OPCODE_CLOSE, NULL, 0);
#ifdef _WIN32
        closesocket(g_relay.sock);
#else
        close(g_relay.sock);
#endif
        g_relay.connected = false;
    }
}

bool relay_is_connected(void)
{
    return g_relay.connected;
}
