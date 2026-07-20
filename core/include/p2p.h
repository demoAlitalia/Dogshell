#ifndef DOGAGENT_P2P_H
#define DOGAGENT_P2P_H

#include <stdint.h>
#include <stdbool.h>

typedef enum {
    NAT_UNKNOWN   = 0,
    NAT_NONE      = 1,  
    NAT_FULL      = 2,  
    NAT_RESTRICTED = 3, 
    NAT_PORT      = 4,  
    NAT_SYMMETRIC = 5,  
} NatType;

int p2p_init(void);

NatType p2p_detect_nat(const char *stun_host, uint16_t stun_port);

int p2p_hole_punch(const char *remote_host, uint16_t remote_port,
                   uint8_t *local_addr, uint16_t *local_port);

int p2p_get_local_ip(char *buf, size_t buf_len);

void p2p_cleanup(void);

#endif 
