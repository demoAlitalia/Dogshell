#include "dogagent.h"
#include "protocol.h"
#include "crypto.h"
#include "binding.h"
#include "lan_discover.h"
#include "tcp_conn.h"
#include "relay.h"
#include "sodium_stub.h"
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <time.h>

/* Forward declaration */
static void on_message(TcpConn *conn, const Message *msg, void *user_data);

#ifdef _WIN32
#include <winsock2.h>
#include <ws2tcpip.h>
#include <direct.h>
#include <windows.h>
#define mkdir(path, mode) _mkdir(path)
#define sleep_sec(s) Sleep((s)*1000)
#pragma comment(lib, "ws2_32.lib")
#else
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <unistd.h>
#include <sys/stat.h>
#include <sys/types.h>
#define sleep_sec(s) sleep(s)
#endif

struct DogAgentCtx {
    DogAgentRole role;
    ConnMode mode;
    DogAgentStatus status;
    char relay_url[256];

    /* Identity */
    uint8_t my_id[16];
    uint8_t my_secret[32];
    uint8_t my_pub[32];

    /* Peer */
    uint8_t peer_id[16];
    uint8_t peer_pub[32];
    uint8_t shared_key[32];

    /* Connections */
    int lan_fd;
    TcpConn *tcp_conn;
    TcpConn *tcp_server;

    /* Binding */
    BindingInfo binding;
    char binding_path[512];
    char config_dir[512];

    /* Callbacks */
    OnCommandCallback on_command;
    void *on_command_data;
    OnResultCallback on_result;
    void *on_result_data;
    OnStatusCallback on_status;
    void *on_status_data;
    OnConnectCallback on_connect;
    void *on_connect_data;
};

static void generate_random_id(uint8_t id[16])
{
    for (int i = 0; i < 16; i++) {
        id[i] = (uint8_t)(rand() & 0xFF);
    }
}

static void generate_pairing_code(char *code, size_t len)
{
    const char chars[] = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
    for (size_t i = 0; i < len; i++) {
        code[i] = chars[rand() % (sizeof(chars) - 1)];
    }
    code[len] = '\0';
}

static void get_config_dir(char *buf, size_t buf_len)
{
    const char *home = NULL;
#ifdef _WIN32
    home = getenv("USERPROFILE");
#else
    home = getenv("HOME");
#endif
    if (home) {
        snprintf(buf, buf_len, "%s/.dogagent", home);
    } else {
        snprintf(buf, buf_len, ".dogagent");
    }
}

DogAgentCtx* dogagent_init(DogAgentRole role)
{
    if (crypto_init() != 0) return NULL;

    DogAgentCtx *ctx = (DogAgentCtx*)calloc(1, sizeof(DogAgentCtx));
    if (!ctx) return NULL;

    ctx->role = role;
    ctx->mode = MODE_AUTO;
    ctx->status = STATUS_DISCONNECTED;
    ctx->lan_fd = -1;

    /* Seed random */
    srand((unsigned int)time(NULL));

    /* Generate identity */
    crypto_keygen(ctx->my_pub, ctx->my_secret);
    generate_random_id(ctx->my_id);

    /* Get config directory */
    get_config_dir(ctx->config_dir, sizeof(ctx->config_dir));

    /* Create config directory if it doesn't exist */
    mkdir(ctx->config_dir, 0755);

    /* Set binding path */
    snprintf(ctx->binding_path, sizeof(ctx->binding_path),
             "%s/binding.enc", ctx->config_dir);

    return ctx;
}

void dogagent_set_mode(DogAgentCtx *ctx, ConnMode mode)
{
    if (ctx) ctx->mode = mode;
}

void dogagent_set_relay_url(DogAgentCtx *ctx, const char *url)
{
    if (ctx && url) {
        strncpy(ctx->relay_url, url, sizeof(ctx->relay_url) - 1);
    }
}

void dogagent_set_command_callback(DogAgentCtx *ctx, OnCommandCallback cb, void *user_data)
{
    if (ctx) {
        ctx->on_command = cb;
        ctx->on_command_data = user_data;
    }
}

void dogagent_set_result_callback(DogAgentCtx *ctx, OnResultCallback cb, void *user_data)
{
    if (ctx) {
        ctx->on_result = cb;
        ctx->on_result_data = user_data;
    }
}

void dogagent_set_status_callback(DogAgentCtx *ctx, OnStatusCallback cb, void *user_data)
{
    if (ctx) {
        ctx->on_status = cb;
        ctx->on_status_data = user_data;
    }
}

void dogagent_set_connect_callback(DogAgentCtx *ctx, OnConnectCallback cb, void *user_data)
{
    if (ctx) {
        ctx->on_connect = cb;
        ctx->on_connect_data = user_data;
    }
}

int dogagent_start_binding(DogAgentCtx *ctx, char *pairing_code, size_t code_len)
{
    if (!ctx || !pairing_code) return -1;

    /* Generate pairing code */
    generate_pairing_code(pairing_code, 6);

    /* Start UDP listener for discovery */
    ctx->lan_fd = lan_discover_start_listen(DOGAGENT_PORT_DISCOVER);
    if (ctx->lan_fd < 0) return -1;

    ctx->status = STATUS_CONNECTING;
    return 0;
}

static void on_relay_message(const uint8_t *from_id, const uint8_t *data,
                             size_t data_len, void *user_data)
{
    DogAgentCtx *ctx = (DogAgentCtx*)user_data;
    if (!ctx) return;

    /* Store peer ID */
    memcpy(ctx->peer_id, from_id, 16);

    /* Create a temporary Message to dispatch */
    if (data_len >= sizeof(MsgHeader)) {
        Message msg;
        memset(&msg, 0, sizeof(msg));
        memcpy(&msg.header, data, sizeof(MsgHeader));
        size_t payload_len = data_len - sizeof(MsgHeader);
        if (payload_len > DOGAGENT_MAX_MSG) payload_len = DOGAGENT_MAX_MSG;
        memcpy(msg.payload, data + sizeof(MsgHeader), payload_len);

        /* Dispatch to message handler */
        on_message(NULL, &msg, user_data);
    }
}

int dogagent_connect(DogAgentCtx *ctx)
{
    if (!ctx) return -1;

    if (ctx->mode == MODE_LAN || ctx->mode == MODE_AUTO) {
        /* Try LAN first */
        ctx->lan_fd = lan_discover_start_listen(DOGAGENT_PORT_DISCOVER);
        if (ctx->lan_fd >= 0) {
            ctx->mode = MODE_LAN;
            ctx->status = STATUS_CONNECTING;
            return 0;
        }
    }

    if (ctx->mode == MODE_CLOUD || ctx->mode == MODE_AUTO) {
        /* Connect to relay server */
        if (ctx->relay_url[0] != '\0') {
            if (relay_init(ctx->relay_url, ctx->my_id) == 0) {
                relay_set_callback(on_relay_message, ctx);
                ctx->mode = MODE_CLOUD;
                ctx->status = STATUS_CONNECTED;

                /* Notify connect callback */
                if (ctx->on_connect) {
                    ctx->on_connect(ctx->relay_url, ctx->on_connect_data);
                }
                return 0;
            }
        }
    }

    return -1;
}

int dogagent_send_command(DogAgentCtx *ctx, const char *command)
{
    if (!ctx || !command) return -1;
    if (ctx->status != STATUS_CONNECTED) return -1;
    if (ctx->role != ROLE_MASTER) return -1;

    if (ctx->mode == MODE_LAN && ctx->tcp_conn) {
        /* LAN mode: use TCP */
        size_t cmd_len = strlen(command);
        return tcp_send_msg(ctx->tcp_conn, MSG_COMMAND,
                            (const uint8_t*)command, (uint32_t)cmd_len);
    } else if (ctx->mode == MODE_CLOUD) {
        /* Cloud mode: use relay */
        /* Build protocol message */
        uint8_t msg_buf[DOGAGENT_MAX_MSG];
        MsgHeader hdr;
        memset(&hdr, 0, sizeof(hdr));
        hdr.magic = DOGAGENT_MAGIC;
        hdr.msg_type = MSG_COMMAND;
        hdr.payload_len = (uint32_t)strlen(command);

        msg_header_serialize(&hdr, msg_buf, sizeof(msg_buf));
        memcpy(msg_buf + sizeof(MsgHeader), command, strlen(command));

        return relay_send(ctx->peer_id, msg_buf, sizeof(MsgHeader) + strlen(command));
    }

    return -1;
}

int dogagent_send_result(DogAgentCtx *ctx, const char *command_id,
                         bool success, const char *result, const char *error)
{
    if (!ctx) return -1;
    if (ctx->status != STATUS_CONNECTED) return -1;
    if (ctx->role != ROLE_DOG) return -1;

    /* Build JSON result: {"command_id":"...","success":true,"result":"...","error":"..."} */
    char json[68000];
    int len = snprintf(json, sizeof(json),
        "{\"command_id\":\"%s\",\"success\":%s,\"result\":\"%s\",\"error\":\"%s\"}",
        command_id ? command_id : "",
        success ? "true" : "false",
        result ? result : "",
        error ? error : "");

    if (len < 0 || (size_t)len >= sizeof(json)) return -1;

    if (ctx->mode == MODE_LAN && ctx->tcp_conn) {
        /* LAN mode: use TCP */
        return tcp_send_msg(ctx->tcp_conn, MSG_COMMAND_RESULT,
                            (const uint8_t*)json, (uint32_t)len);
    } else if (ctx->mode == MODE_CLOUD) {
        /* Cloud mode: use relay */
        uint8_t msg_buf[DOGAGENT_MAX_MSG];
        MsgHeader hdr;
        memset(&hdr, 0, sizeof(hdr));
        hdr.magic = DOGAGENT_MAGIC;
        hdr.msg_type = MSG_COMMAND_RESULT;
        hdr.payload_len = (uint32_t)len;

        msg_header_serialize(&hdr, msg_buf, sizeof(msg_buf));
        memcpy(msg_buf + sizeof(MsgHeader), json, len);

        return relay_send(ctx->peer_id, msg_buf, sizeof(MsgHeader) + len);
    }

    return -1;
}

DogAgentStatus dogagent_get_status(DogAgentCtx *ctx)
{
    if (!ctx) return STATUS_DISCONNECTED;
    return ctx->status;
}

static void on_message(TcpConn *conn, const Message *msg, void *user_data)
{
    DogAgentCtx *ctx = (DogAgentCtx*)user_data;
    if (!ctx || !msg) return;

    switch (msg->header.msg_type) {
        case MSG_COMMAND:
            /* Dog received a command */
            if (ctx->role == ROLE_DOG && ctx->on_command) {
                DogAgentCommand cmd;
                memset(&cmd, 0, sizeof(cmd));

                /* Parse JSON payload: {"id":"...","text":"...","level":N} */
                const char *payload = (const char*)msg->payload;
                /* Simple JSON parsing - extract fields */
                const char *p;

                /* Extract id */
                p = strstr(payload, "\"id\"");
                if (p) {
                    p = strchr(p, ':');
                    if (p) {
                        p = strchr(p, '"');
                        if (p) {
                            p++;
                            const char *end = strchr(p, '"');
                            if (end && (size_t)(end - p) < sizeof(cmd.id) - 1) {
                                memcpy(cmd.id, p, end - p);
                            }
                        }
                    }
                }

                /* Extract text */
                p = strstr(payload, "\"text\"");
                if (p) {
                    p = strchr(p, ':');
                    if (p) {
                        p = strchr(p, '"');
                        if (p) {
                            p++;
                            const char *end = strchr(p, '"');
                            if (end && (size_t)(end - p) < sizeof(cmd.text) - 1) {
                                memcpy(cmd.text, p, end - p);
                            }
                        }
                    }
                }

                /* Extract level */
                p = strstr(payload, "\"level\"");
                if (p) {
                    p = strchr(p, ':');
                    if (p) {
                        p++;
                        cmd.level = (CommandLevel)atoi(p);
                    }
                }

                /* Default level */
                if (cmd.level == 0) cmd.level = CMD_LEVEL_SIMPLE;

                ctx->on_command(&cmd, ctx->on_command_data);
            }
            break;

        case MSG_COMMAND_RESULT:
            /* Master received a result */
            if (ctx->role == ROLE_MASTER && ctx->on_result) {
                DogAgentResult result;
                memset(&result, 0, sizeof(result));

                /* Parse JSON payload: {"command_id":"...","success":true,"result":"...","error":"..."} */
                const char *payload = (const char*)msg->payload;
                const char *p;

                /* Extract command_id */
                p = strstr(payload, "\"command_id\"");
                if (p) {
                    p = strchr(p, ':');
                    if (p) {
                        p = strchr(p, '"');
                        if (p) {
                            p++;
                            const char *end = strchr(p, '"');
                            if (end && (size_t)(end - p) < sizeof(result.command_id) - 1) {
                                memcpy(result.command_id, p, end - p);
                            }
                        }
                    }
                }

                /* Extract success */
                p = strstr(payload, "\"success\"");
                if (p) {
                    p = strchr(p, ':');
                    if (p) {
                        p++;
                        while (*p == ' ') p++;
                        result.success = (strncmp(p, "true", 4) == 0);
                    }
                }

                /* Extract result */
                p = strstr(payload, "\"result\"");
                if (p) {
                    p = strchr(p, ':');
                    if (p) {
                        p = strchr(p, '"');
                        if (p) {
                            p++;
                            const char *end = strchr(p, '"');
                            if (end && (size_t)(end - p) < sizeof(result.result) - 1) {
                                memcpy(result.result, p, end - p);
                            }
                        }
                    }
                }

                /* Extract error */
                p = strstr(payload, "\"error\"");
                if (p) {
                    p = strchr(p, ':');
                    if (p) {
                        p = strchr(p, '"');
                        if (p) {
                            p++;
                            const char *end = strchr(p, '"');
                            if (end && (size_t)(end - p) < sizeof(result.error) - 1) {
                                memcpy(result.error, p, end - p);
                            }
                        }
                    }
                }

                ctx->on_result(&result, ctx->on_result_data);
            }
            break;

        case MSG_HEARTBEAT:
            /* Update peer status */
            if (ctx->on_status) {
                ctx->on_status(STATUS_CONNECTED, ctx->on_status_data);
            }
            break;

        case MSG_STATUS_RESPONSE:
            /* Update dog status */
            if (ctx->on_status) {
                ctx->on_status(ctx->status, ctx->on_status_data);
            }
            break;
    }
}

void dogagent_run(DogAgentCtx *ctx)
{
    if (!ctx) return;

    /* Start TCP server for incoming connections (LAN mode) */
    if (ctx->mode == MODE_LAN || ctx->mode == MODE_AUTO) {
        ctx->tcp_server = tcp_server_start(DOGAGENT_PORT_TCP, on_message, ctx);
    }

    while (ctx->status != STATUS_DISCONNECTED) {
        if (ctx->mode == MODE_LAN) {
            /* LAN mode: broadcast and listen */
            if (ctx->lan_fd >= 0) {
                BroadcastMsg bcast;
                memset(&bcast, 0, sizeof(bcast));
                bcast.magic = DOGAGENT_MAGIC;
                memcpy(bcast.id, ctx->my_id, 16);
                bcast.role = (ctx->role == ROLE_MASTER) ? 1 : 2;
                bcast.tcp_port = DOGAGENT_PORT_TCP;

                lan_discover_send_broadcast(ctx->lan_fd, &bcast);

                /* Check for incoming broadcasts */
                BroadcastMsg incoming;
                if (lan_discover_recv_broadcast(ctx->lan_fd, &incoming) == 0) {
                    if (incoming.magic == DOGAGENT_MAGIC) {
                        /* Found peer, connect */
                        struct in_addr addr;
                        addr.s_addr = incoming.ip_addr;
                        char *peer_ip = inet_ntoa(addr);

                        ctx->tcp_conn = tcp_connect(peer_ip, incoming.tcp_port,
                                                    on_message, ctx);
                        if (ctx->tcp_conn) {
                            ctx->status = STATUS_CONNECTED;
                            memcpy(ctx->peer_id, incoming.id, 16);

                            /* Notify connect callback */
                            if (ctx->on_connect) {
                                ctx->on_connect(peer_ip, ctx->on_connect_data);
                            }
                        }
                    }
                }
            }

            /* Run TCP event loop */
            tcp_run_loop();

        } else if (ctx->mode == MODE_CLOUD) {
            /* Cloud mode: run relay event loop */
            if (relay_is_connected()) {
                relay_run();
            } else {
                /* Disconnected from relay */
                ctx->status = STATUS_DISCONNECTED;
            }
        }

        /* Small delay to prevent busy-waiting */
        sleep_sec(1);
    }
}

void dogagent_cleanup(DogAgentCtx *ctx)
{
    if (!ctx) return;
    if (ctx->lan_fd >= 0) lan_discover_stop(ctx->lan_fd);
    if (ctx->tcp_conn) tcp_close(ctx->tcp_conn);
    if (ctx->tcp_server) tcp_close(ctx->tcp_server);
    if (ctx->mode == MODE_CLOUD) relay_disconnect();
    free(ctx);
}
