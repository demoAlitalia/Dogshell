#ifndef DOGAGENT_P2P_H
#define DOGAGENT_P2P_H

#include <stdint.h>
#include <stdbool.h>

/* NAT type detection */
typedef enum {
    NAT_UNKNOWN   = 0,
    NAT_NONE      = 1,  /* No NAT, public IP */
    NAT_FULL      = 2,  /* Full cone NAT */
    NAT_RESTRICTED = 3, /* Restricted cone NAT */
    NAT_PORT      = 4,  /* Port restricted cone */
    NAT_SYMMETRIC = 5,  /* Symmetric NAT */
} NatType;

/* Initialize P2P subsystem */
int p2p_init(void);

/* Detect local NAT type via STUN */
NatType p2p_detect_nat(const char *stun_host, uint16_t stun_port);

/* Attempt UDP hole-punch to remote */
int p2p_hole_punch(const char *remote_host, uint16_t remote_port,
                   uint8_t *local_addr, uint16_t *local_port);

/* Get local IP address */
int p2p_get_local_ip(char *buf, size_t buf_len);

/* Cleanup */
void p2p_cleanup(void);

#endif /* DOGAGENT_P2P_H */
