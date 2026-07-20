#ifndef DOGAGENT_LAN_DISCOVER_H
#define DOGAGENT_LAN_DISCOVER_H

#include <stdint.h>
#include <stdbool.h>

typedef struct {
    uint32_t magic;
    uint8_t  id[16];       
    uint8_t  role;         
    uint16_t tcp_port;     
    uint32_t ip_addr;      
} __attribute__((packed)) BroadcastMsg;

int lan_discover_start_listen(uint16_t port);

int lan_discover_send_broadcast(int fd, const BroadcastMsg *msg);

int lan_discover_recv_broadcast(int fd, BroadcastMsg *msg);

int lan_discover_stop(int fd);

#endif 
