#ifndef DOGAGENT_TCP_CONN_H
#define DOGAGENT_TCP_CONN_H

#include <stdint.h>
#include <stdbool.h>
#include "protocol.h"

/* Connection handle */
typedef struct TcpConn TcpConn;

/* Callback for received messages */
typedef void (*TcpMsgCallback)(TcpConn *conn, const Message *msg, void *user_data);

/* Start TCP server (listening) */
TcpConn* tcp_server_start(uint16_t port, TcpMsgCallback cb, void *user_data);

/* Connect to remote TCP server */
TcpConn* tcp_connect(const char *host, uint16_t port, TcpMsgCallback cb, void *user_data);

/* Send a message over connection */
int tcp_send(TcpConn *conn, const Message *msg);

/* Send raw payload with header */
int tcp_send_msg(TcpConn *conn, uint8_t msg_type, const uint8_t *payload, uint32_t len);

/* Get connection remote address as string */
const char* tcp_remote_addr(TcpConn *conn);

/* Check if connection is alive */
bool tcp_is_alive(TcpConn *conn);

/* Close connection */
void tcp_close(TcpConn *conn);

/* Run event loop (blocking) */
void tcp_run_loop(void);

#endif /* DOGAGENT_TCP_CONN_H */
