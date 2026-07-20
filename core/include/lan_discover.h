#ifndef DOGAGENT_LAN_DISCOVER_H
#define DOGAGENT_LAN_DISCOVER_H

#include <stdint.h>
#include <stdbool.h>

/* Broadcast payload */
typedef struct {
    uint32_t magic;
    uint8_t  id[16];       /* dog_id or master_id */
    uint8_t  role;         /* 0=unknown, 1=master, 2=dog */
    uint16_t tcp_port;     /* listening TCP port */
    uint32_t ip_addr;      /* sender IP (network order) */
} __attribute__((packed)) BroadcastMsg;

/* Start UDP broadcast listener (non-blocking, returns fd) */
int lan_discover_start_listen(uint16_t port);

/* Send a broadcast packet */
int lan_discover_send_broadcast(int fd, const BroadcastMsg *msg);

/* Receive a broadcast packet (blocking) */
int lan_discover_recv_broadcast(int fd, BroadcastMsg *msg);

/* Stop listening */
int lan_discover_stop(int fd);

#endif /* DOGAGENT_LAN_DISCOVER_H */
