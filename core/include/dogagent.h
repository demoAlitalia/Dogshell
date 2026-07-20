#ifndef DOGAGENT_H
#define DOGAGENT_H

#include <stdint.h>
#include <stdbool.h>

typedef enum {
    ROLE_UNKNOWN = 0,
    ROLE_MASTER  = 1,
    ROLE_DOG     = 2,
} DogAgentRole;

typedef enum {
    MODE_AUTO    = 0,
    MODE_LAN     = 1,
    MODE_CLOUD   = 2,
    MODE_P2P     = 3,
} ConnMode;

typedef enum {
    STATUS_DISCONNECTED = 0,
    STATUS_CONNECTING   = 1,
    STATUS_CONNECTED    = 2,
    STATUS_FINDING      = 3,  
    STATUS_BOUND        = 4,
} DogAgentStatus;

typedef enum {
    CMD_LEVEL_SIMPLE  = 1,  
    CMD_LEVEL_TOOL    = 2,  
    CMD_LEVEL_COMPLEX = 3,  
    CMD_LEVEL_PATROL  = 4,  
} CommandLevel;

typedef struct {
    char id[64];
    char text[4096];
    CommandLevel level;
} DogAgentCommand;

typedef struct {
    char command_id[64];
    bool success;
    char result[65536];
    char error[1024];
} DogAgentResult;

typedef void (*OnCommandCallback)(const DogAgentCommand *cmd, void *user_data);
typedef void (*OnResultCallback)(const DogAgentResult *result, void *user_data);
typedef void (*OnStatusCallback)(DogAgentStatus status, void *user_data);
typedef void (*OnConnectCallback)(const char *peer_ip, void *user_data);

typedef struct DogAgentCtx DogAgentCtx;

DogAgentCtx* dogagent_init(DogAgentRole role);

void dogagent_set_mode(DogAgentCtx *ctx, ConnMode mode);
void dogagent_set_relay_url(DogAgentCtx *ctx, const char *url);

void dogagent_set_command_callback(DogAgentCtx *ctx, OnCommandCallback cb, void *user_data);
void dogagent_set_result_callback(DogAgentCtx *ctx, OnResultCallback cb, void *user_data);
void dogagent_set_status_callback(DogAgentCtx *ctx, OnStatusCallback cb, void *user_data);
void dogagent_set_connect_callback(DogAgentCtx *ctx, OnConnectCallback cb, void *user_data);

int dogagent_start_binding(DogAgentCtx *ctx, char *pairing_code, size_t code_len);

int dogagent_connect(DogAgentCtx *ctx);

int dogagent_send_command(DogAgentCtx *ctx, const char *command);

int dogagent_send_result(DogAgentCtx *ctx, const char *command_id,
                         bool success, const char *result, const char *error);

DogAgentStatus dogagent_get_status(DogAgentCtx *ctx);

void dogagent_run(DogAgentCtx *ctx);

void dogagent_cleanup(DogAgentCtx *ctx);

#endif 
