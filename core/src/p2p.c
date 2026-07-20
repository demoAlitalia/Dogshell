#include "p2p.h"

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

#include <string.h>
#include <stdlib.h>
#include <time.h>

/* STUN message types */
#define STUN_BINDING_REQUEST   0x0001
#define STUN_BINDING_RESPONSE  0x0101
#define STUN_MAGIC_COOKIE      0x2112A442

/* STUN attribute types */
#define STUN_ATTR_MAPPED_ADDR    0x0001
#define STUN_ATTR_XOR_MAPPED     0x0020

typedef struct {
    uint16_t msg_type;
    uint16_t msg_len;
    uint32_t magic_cookie;
    uint8_t  transaction_id[12];
} __attribute__((packed)) StunHeader;

typedef struct {
    uint16_t attr_type;
    uint16_t attr_len;
} __attribute__((packed)) StunAttr;

int p2p_init(void)
{
#ifdef _WIN32
    WSADATA wsa;
    if (WSAStartup(MAKEWORD(2, 2), &wsa) != 0)
        return -1;
#endif
    srand((unsigned int)time(NULL));
    return 0;
}

NatType p2p_detect_nat(const char *stun_host, uint16_t stun_port)
{
    /* Create UDP socket */
    int fd = socket(AF_INET, SOCK_DGRAM, 0);
    if (fd < 0) return NAT_UNKNOWN;

    /* Resolve STUN server */
    struct hostent *he = gethostbyname(stun_host);
    if (!he) {
#ifdef _WIN32
        closesocket(fd);
#else
        close(fd);
#endif
        return NAT_UNKNOWN;
    }

    struct sockaddr_in stun_addr;
    memset(&stun_addr, 0, sizeof(stun_addr));
    stun_addr.sin_family = AF_INET;
    stun_addr.sin_port = htons(stun_port);
    memcpy(&stun_addr.sin_addr, he->h_addr, he->h_length);

    /* Build STUN binding request */
    StunHeader req;
    memset(&req, 0, sizeof(req));
    req.msg_type = htons(STUN_BINDING_REQUEST);
    req.msg_len = htons(0);
    req.magic_cookie = htonl(STUN_MAGIC_COOKIE);
    for (int i = 0; i < 12; i++) req.transaction_id[i] = rand() & 0xFF;

    /* Send request */
    sendto(fd, (const char*)&req, sizeof(req), 0,
           (struct sockaddr*)&stun_addr, sizeof(stun_addr));

    /* Set timeout */
    struct timeval tv = {3, 0};
    setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, (const char*)&tv, sizeof(tv));

    /* Receive response */
    uint8_t buf[512];
    struct sockaddr_in from;
#ifdef _WIN32
    int from_len = sizeof(from);
#else
    socklen_t from_len = sizeof(from);
#endif
    int n = recvfrom(fd, (char*)buf, sizeof(buf), 0,
                     (struct sockaddr*)&from, &from_len);

#ifdef _WIN32
    closesocket(fd);
#else
    close(fd);
#endif

    if (n < (int)sizeof(StunHeader)) return NAT_UNKNOWN;

    /* Parse response */
    StunHeader *resp = (StunHeader*)buf;
    if (ntohs(resp->msg_type) != STUN_BINDING_RESPONSE) return NAT_UNKNOWN;
    if (ntohl(resp->magic_cookie) != STUN_MAGIC_COOKIE) return NAT_UNKNOWN;

    /* Check if mapped address differs from local */
    char local_ip[INET_ADDRSTRLEN];
    p2p_get_local_ip(local_ip, sizeof(local_ip));
    char *mapped_ip = inet_ntoa(from.sin_addr);

    if (strcmp(local_ip, mapped_ip) == 0) {
        return NAT_NONE;  /* Public IP, no NAT */
    }

    /* Different IPs = behind NAT */
    /* Simplified: assume full cone NAT */
    return NAT_FULL;
}

int p2p_hole_punch(const char *remote_host, uint16_t remote_port,
                   uint8_t *local_addr, uint16_t *local_port)
{
    int fd = socket(AF_INET, SOCK_DGRAM, 0);
    if (fd < 0) return -1;

    /* Bind to any port */
    struct sockaddr_in local;
    memset(&local, 0, sizeof(local));
    local.sin_family = AF_INET;
    local.sin_addr.s_addr = INADDR_ANY;
    local.sin_port = 0;  /* Let OS choose */

    if (bind(fd, (struct sockaddr*)&local, sizeof(local)) < 0) {
#ifdef _WIN32
        closesocket(fd);
#else
        close(fd);
#endif
        return -1;
    }

    /* Get bound port */
#ifdef _WIN32
    int addrlen = sizeof(local);
#else
    socklen_t addrlen = sizeof(local);
#endif
    getsockname(fd, (struct sockaddr*)&local, &addrlen);

    if (local_port) *local_port = ntohs(local.sin_port);

    /* Send dummy packet to punch hole */
    struct sockaddr_in remote;
    memset(&remote, 0, sizeof(remote));
    remote.sin_family = AF_INET;
    remote.sin_port = htons(remote_port);
    remote.sin_addr.s_addr = inet_addr(remote_host);

    uint8_t punch = 0x48;  /* 'H' for hole-punch */
    sendto(fd, (const char*)&punch, 1, 0,
           (struct sockaddr*)&remote, sizeof(remote));

    return fd;
}

int p2p_get_local_ip(char *buf, size_t buf_len)
{
    /* Use a dummy UDP connection to determine local IP */
    int fd = socket(AF_INET, SOCK_DGRAM, 0);
    if (fd < 0) return -1;

    struct sockaddr_in addr;
    memset(&addr, 0, sizeof(addr));
    addr.sin_family = AF_INET;
    addr.sin_port = htons(80);
    addr.sin_addr.s_addr = inet_addr("8.8.8.8");

    if (connect(fd, (struct sockaddr*)&addr, sizeof(addr)) < 0) {
#ifdef _WIN32
        closesocket(fd);
#else
        close(fd);
#endif
        return -1;
    }

#ifdef _WIN32
    int addrlen = sizeof(addr);
#else
    socklen_t addrlen = sizeof(addr);
#endif
    getsockname(fd, (struct sockaddr*)&addr, &addrlen);

    /* Use inet_ntoa for compatibility */
    const char *ip = inet_ntoa(addr.sin_addr);
    strncpy(buf, ip, buf_len - 1);
    buf[buf_len - 1] = '\0';

#ifdef _WIN32
    closesocket(fd);
#else
    close(fd);
#endif
    return 0;
}

void p2p_cleanup(void)
{
#ifdef _WIN32
    WSACleanup();
#endif
}
