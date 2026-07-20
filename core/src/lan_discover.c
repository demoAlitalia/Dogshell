#include "lan_discover.h"
#include "protocol.h"

#ifdef _WIN32
#include <winsock2.h>
#include <ws2tcpip.h>
#pragma comment(lib, "ws2_32.lib")
#else
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <unistd.h>
#endif

#include <string.h>

static int g_initialized = 0;

static void init_network(void)
{
    if (g_initialized) return;
#ifdef _WIN32
    WSADATA wsa;
    WSAStartup(MAKEWORD(2, 2), &wsa);
#endif
    g_initialized = 1;
}

int lan_discover_start_listen(uint16_t port)
{
    init_network();

    int fd = socket(AF_INET, SOCK_DGRAM, 0);
    if (fd < 0) return -1;

    /* Allow address reuse */
    int reuse = 1;
    setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, (const char*)&reuse, sizeof(reuse));

    /* Enable broadcast */
    int broadcast = 1;
    setsockopt(fd, SOL_SOCKET, SO_BROADCAST, (const char*)&broadcast, sizeof(broadcast));

    /* Bind to INADDR_ANY to receive broadcasts */
    struct sockaddr_in addr;
    memset(&addr, 0, sizeof(addr));
    addr.sin_family = AF_INET;
    addr.sin_port = htons(port);
    addr.sin_addr.s_addr = INADDR_ANY;

    if (bind(fd, (struct sockaddr*)&addr, sizeof(addr)) < 0) {
#ifdef _WIN32
        closesocket(fd);
#else
        close(fd);
#endif
        return -1;
    }

    return fd;
}

int lan_discover_send_broadcast(int fd, const BroadcastMsg *msg)
{
    struct sockaddr_in addr;
    memset(&addr, 0, sizeof(addr));
    addr.sin_family = AF_INET;
    addr.sin_port = htons(DOGAGENT_PORT_DISCOVER);
    addr.sin_addr.s_addr = INADDR_BROADCAST;

    int sent = sendto(fd, (const char*)msg, sizeof(*msg), 0,
                      (struct sockaddr*)&addr, sizeof(addr));
    return (sent == (int)sizeof(*msg)) ? 0 : -1;
}

int lan_discover_recv_broadcast(int fd, BroadcastMsg *msg)
{
    struct sockaddr_in from;
#ifdef _WIN32
    int from_len = sizeof(from);
#else
    socklen_t from_len = sizeof(from);
#endif

    int recvd = recvfrom(fd, (char*)msg, sizeof(*msg), 0,
                         (struct sockaddr*)&from, &from_len);
    if (recvd != (int)sizeof(*msg)) return -1;

    /* Store sender IP */
    msg->ip_addr = from.sin_addr.s_addr;
    return 0;
}

int lan_discover_stop(int fd)
{
    if (fd < 0) return -1;
#ifdef _WIN32
    closesocket(fd);
#else
    close(fd);
#endif
    return 0;
}
