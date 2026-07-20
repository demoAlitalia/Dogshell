#ifndef DOGAGENT_H
#define DOGAGENT_H

#include <stdint.h>
#include <stdbool.h>

/* Role */
typedef enum {
    ROLE_UNKNOWN = 0,
    ROLE_MASTER  = 1,
    ROLE_DOG     = 2,
} DogAgentRole;

/* Connection mode */
typedef enum {
    MODE_AUTO    = 0,
    MODE_LAN     = 1,
    MODE_CLOUD   = 2,
    MODE_P2P     = 3,
} ConnMode;

/* Status */
typedef enum {
    STATUS_DISCONNECTED = 0,
    STATUS_CONNECTING   = 1,
    STATUS_CONNECTED    = 2,
    STATUS_FINDING      = 3,  /* Dog is searching for master */
    STATUS_BOUND        = 4,
} DogAgentStatus;

/* Command levels */
typedef enum {
    CMD_LEVEL_SIMPLE  = 1,  /* Direct response */
    CMD_LEVEL_TOOL    = 2,  /* Tool execution */
    CMD_LEVEL_COMPLEX = 3,  /* AI-powered decomposition */
    CMD_LEVEL_PATROL  = 4,  /* Continuous monitoring */
} CommandLevel;

/* Command structure */
typedef struct {
    char id[64];
    char text[4096];
    CommandLevel level;
} DogAgentCommand;

/* Command result structure */
typedef struct {
    char command_id[64];
    bool success;
    char result[65536];
    char error[1024];
} DogAgentResult;

/* Callback types */
typedef void (*OnCommandCallback)(const DogAgentCommand *cmd, void *user_data);
typedef void (*OnResultCallback)(const DogAgentResult *result, void *user_data);
typedef void (*OnStatusCallback)(DogAgentStatus status, void *user_data);
typedef void (*OnConnectCallback)(const char *peer_ip, void *user_data);

/* Opaque context */
typedef struct DogAgentCtx DogAgentCtx;

/* Initialize the library */
DogAgentCtx* dogagent_init(DogAgentRole role);

/* Configure connection */
void dogagent_set_mode(DogAgentCtx *ctx, ConnMode mode);
void dogagent_set_relay_url(DogAgentCtx *ctx, const char *url);

/* Set callbacks */
void dogagent_set_command_callback(DogAgentCtx *ctx, OnCommandCallback cb, void *user_data);
void dogagent_set_result_callback(DogAgentCtx *ctx, OnResultCallback cb, void *user_data);
void dogagent_set_status_callback(DogAgentCtx *ctx, OnStatusCallback cb, void *user_data);
void dogagent_set_connect_callback(DogAgentCtx *ctx, OnConnectCallback cb, void *user_data);

/* Start binding ceremony */
int dogagent_start_binding(DogAgentCtx *ctx, char *pairing_code, size_t code_len);

/* Connect to peer */
int dogagent_connect(DogAgentCtx *ctx);

/* Send command (master side) */
int dogagent_send_command(DogAgentCtx *ctx, const char *command);

/* Send command result (dog side) */
int dogagent_send_result(DogAgentCtx *ctx, const char *command_id,
                         bool success, const char *result, const char *error);

/* Get current status */
DogAgentStatus dogagent_get_status(DogAgentCtx *ctx);

/* Run event loop (blocking) */
void dogagent_run(DogAgentCtx *ctx);

/* Cleanup */
void dogagent_cleanup(DogAgentCtx *ctx);

#endif /* DOGAGENT_H */
