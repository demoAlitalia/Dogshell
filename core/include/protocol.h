#ifndef DOGAGENT_PROTOCOL_H
#define DOGAGENT_PROTOCOL_H

#include <stdint.h>
#include <stddef.h>

#define DOGAGENT_MAGIC       0x574F4F46  /* "WOOF" */
#define DOGAGENT_VERSION     1
#define DOGAGENT_MAX_MSG     65536
#define DOGAGENT_PORT_DISCOVER 17720
#define DOGAGENT_PORT_TCP    17721

/* Message types */
typedef enum {
    MSG_HEARTBEAT        = 0x01,
    MSG_BIND_REQUEST     = 0x10,
    MSG_BIND_ACCEPT      = 0x11,
    MSG_BIND_REJECT      = 0x12,
    MSG_COMMAND          = 0x20,
    MSG_COMMAND_RESULT   = 0x21,
    MSG_STATUS_REQUEST   = 0x30,
    MSG_STATUS_RESPONSE  = 0x31,
    MSG_WOOF_BROADCAST   = 0x40,
    MSG_WOOF_REPLY       = 0x41,
} MessageType;

/* Message header (16 bytes, network byte order) */
typedef struct {
    uint32_t magic;
    uint32_t msg_id;
    uint32_t payload_len;
    uint8_t  msg_type;
    uint8_t  flags;
    uint16_t reserved;
} __attribute__((packed)) MsgHeader;

/* Full message in memory */
typedef struct {
    MsgHeader header;
    uint8_t   payload[DOGAGENT_MAX_MSG];
} Message;

/* Serialize header to buffer (16 bytes written) */
int msg_header_serialize(const MsgHeader *hdr, uint8_t *buf, size_t buf_len);

/* Deserialize header from buffer */
int msg_header_deserialize(MsgHeader *hdr, const uint8_t *buf, size_t buf_len);

#endif /* DOGAGENT_PROTOCOL_H */
