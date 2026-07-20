#include "tcp_conn.h"
#include <stdlib.h>
#include <string.h>
#include <stdio.h>

#ifdef _WIN32
#include <winsock2.h>
#include <ws2tcpip.h>
#pragma comment(lib, "ws2_32.lib")
typedef int socklen_t;
#define CLOSESOCKET closesocket
#define SOCK_ERR WSAGetLastError()
#else
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <unistd.h>
#include <errno.h>
#define CLOSESOCKET close
#define SOCK_ERR errno
#endif

#define MAX_CONNECTIONS 32

struct TcpConn {
    int fd;
    TcpMsgCallback callback;
    void *user_data;
    struct sockaddr_in remote_addr;
    bool alive;
};

static TcpConn* conn_pool[MAX_CONNECTIONS];
static int conn_count = 0;

static TcpConn* conn_add(int fd, TcpMsgCallback cb, void *user_data)
{
    if (conn_count >= MAX_CONNECTIONS) return NULL;
    TcpConn *c = (TcpConn*)calloc(1, sizeof(TcpConn));
    if (!c) return NULL;
    c->fd = fd;
    c->callback = cb;
    c->user_data = user_data;
    c->alive = true;
    conn_pool[conn_count++] = c;
    return c;
}

static void conn_remove(TcpConn *c)
{
    for (int i = 0; i < conn_count; i++) {
        if (conn_pool[i] == c) {
            /* Shift remaining */
            for (int j = i; j < conn_count - 1; j++) {
                conn_pool[j] = conn_pool[j + 1];
            }
            conn_count--;
            break;
        }
    }
}

TcpConn* tcp_server_start(uint16_t port, TcpMsgCallback cb, void *user_data)
{
    int fd = socket(AF_INET, SOCK_STREAM, 0);
    if (fd < 0) return NULL;

    int reuse = 1;
    setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, (const char*)&reuse, sizeof(reuse));

    struct sockaddr_in addr;
    memset(&addr, 0, sizeof(addr));
    addr.sin_family = AF_INET;
    addr.sin_port = htons(port);
    addr.sin_addr.s_addr = INADDR_ANY;

    if (bind(fd, (struct sockaddr*)&addr, sizeof(addr)) < 0) {
        CLOSESOCKET(fd);
        return NULL;
    }

    if (listen(fd, 5) < 0) {
        CLOSESOCKET(fd);
        return NULL;
    }

    TcpConn *c = conn_add(fd, cb, user_data);
    if (!c) {
        CLOSESOCKET(fd);
        return NULL;
    }

    /* Store server address info */
    c->remote_addr = addr;
    return c;
}

TcpConn* tcp_connect(const char *host, uint16_t port, TcpMsgCallback cb, void *user_data)
{
    int fd = socket(AF_INET, SOCK_STREAM, 0);
    if (fd < 0) return NULL;

    struct sockaddr_in addr;
    memset(&addr, 0, sizeof(addr));
    addr.sin_family = AF_INET;
    addr.sin_port = htons(port);

    /* Use inet_addr for compatibility with older MinGW */
    addr.sin_addr.s_addr = inet_addr(host);
    if (addr.sin_addr.s_addr == INADDR_NONE) {
        CLOSESOCKET(fd);
        return NULL;
    }

    if (connect(fd, (struct sockaddr*)&addr, sizeof(addr)) < 0) {
        CLOSESOCKET(fd);
        return NULL;
    }

    TcpConn *c = conn_add(fd, cb, user_data);
    if (!c) {
        CLOSESOCKET(fd);
        return NULL;
    }

    memcpy(&c->remote_addr, &addr, sizeof(addr));
    return c;
}

int tcp_send(TcpConn *conn, const Message *msg)
{
    if (!conn || !conn->alive) return -1;

    uint8_t header_buf[sizeof(MsgHeader)];
    msg_header_serialize(&msg->header, header_buf, sizeof(header_buf));

    if (send(conn->fd, (const char*)header_buf, sizeof(header_buf), 0) <= 0) {
        conn->alive = false;
        return -1;
    }

    if (msg->header.payload_len > 0) {
        if (send(conn->fd, (const char*)msg->payload, msg->header.payload_len, 0) <= 0) {
            conn->alive = false;
            return -1;
        }
    }
    return 0;
}

int tcp_send_msg(TcpConn *conn, uint8_t msg_type, const uint8_t *payload, uint32_t len)
{
    Message msg;
    memset(&msg, 0, sizeof(msg));
    msg.header.magic = DOGAGENT_MAGIC;
    msg.header.msg_id = (uint32_t)rand();
    msg.header.payload_len = len;
    msg.header.msg_type = msg_type;
    msg.header.flags = 0;
    msg.header.reserved = 0;
    if (len > 0 && payload) {
        memcpy(msg.payload, payload, len);
    }
    return tcp_send(conn, &msg);
}

const char* tcp_remote_addr(TcpConn *conn)
{
    if (!conn) return NULL;
    /* Use inet_ntoa for compatibility with older MinGW */
    return inet_ntoa(conn->remote_addr.sin_addr);
}

bool tcp_is_alive(TcpConn *conn)
{
    return conn && conn->alive;
}

void tcp_close(TcpConn *conn)
{
    if (!conn) return;
    conn->alive = false;
    CLOSESOCKET(conn->fd);
    conn_remove(conn);
    free(conn);
}

/* Accept a new connection on a server socket */
static TcpConn* tcp_accept(TcpConn *server)
{
    if (!server || !server->alive) return NULL;

    struct sockaddr_in client_addr;
    socklen_t addr_len = sizeof(client_addr);

    int client_fd = accept(server->fd, (struct sockaddr*)&client_addr, &addr_len);
    if (client_fd < 0) return NULL;

    TcpConn *c = conn_add(client_fd, server->callback, server->user_data);
    if (!c) {
        CLOSESOCKET(client_fd);
        return NULL;
    }

    memcpy(&c->remote_addr, &client_addr, sizeof(client_addr));
    return c;
}

/* Read one message from a connection */
static int tcp_read_message(TcpConn *conn, Message *msg)
{
    if (!conn || !conn->alive) return -1;

    uint8_t hdr_buf[sizeof(MsgHeader)];
    int n = recv(conn->fd, (char*)hdr_buf, sizeof(hdr_buf), 0);
    if (n <= 0) {
        conn->alive = false;
        return -1;
    }

    if (msg_header_deserialize(&msg->header, hdr_buf, sizeof(hdr_buf)) < 0) {
        conn->alive = false;
        return -1;
    }

    if (msg->header.payload_len > 0) {
        size_t received = 0;
        while (received < msg->header.payload_len) {
            n = recv(conn->fd, (char*)msg->payload + received,
                     msg->header.payload_len - received, 0);
            if (n <= 0) {
                conn->alive = false;
                return -1;
            }
            received += n;
        }
    }

    return 0;
}

void tcp_run_loop(void)
{
    /* Simple blocking accept + read loop */
    for (int i = 0; i < conn_count; i++) {
        TcpConn *c = conn_pool[i];
        if (!c || !c->alive) continue;

        /* Check for readable data using select */
        fd_set readfds;
        struct timeval tv = {0, 0};  /* Non-blocking */

        FD_ZERO(&readfds);
        FD_SET(c->fd, &readfds);

        if (select(c->fd + 1, &readfds, NULL, NULL, &tv) > 0) {
            if (FD_ISSET(c->fd, &readfds)) {
                /* Check if this is a server socket */
                /* Simplified: try to accept or read */
                Message msg;
                if (tcp_read_message(c, &msg) == 0) {
                    if (c->callback) {
                        c->callback(c, &msg, c->user_data);
                    }
                }
            }
        }
    }
}
