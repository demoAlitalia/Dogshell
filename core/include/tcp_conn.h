#ifndef DOGAGENT_TCP_CONN_H
#define DOGAGENT_TCP_CONN_H

#include <stdint.h>
#include <stdbool.h>
#include "protocol.h"

typedef struct TcpConn TcpConn;

typedef void (*TcpMsgCallback)(TcpConn *conn, const Message *msg, void *user_data);

TcpConn* tcp_server_start(uint16_t port, TcpMsgCallback cb, void *user_data);

TcpConn* tcp_connect(const char *host, uint16_t port, TcpMsgCallback cb, void *user_data);

int tcp_send(TcpConn *conn, const Message *msg);

int tcp_send_msg(TcpConn *conn, uint8_t msg_type, const uint8_t *payload, uint32_t len);

const char* tcp_remote_addr(TcpConn *conn);

bool tcp_is_alive(TcpConn *conn);

void tcp_close(TcpConn *conn);

void tcp_run_loop(void);

#endif 
