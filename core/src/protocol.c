#include "protocol.h"
#include <string.h>

int msg_header_serialize(const MsgHeader *hdr, uint8_t *buf, size_t buf_len)
{
    if (buf_len < sizeof(MsgHeader))
        return -1;

    uint32_t magic = hdr->magic;
    uint32_t msg_id = hdr->msg_id;
    uint32_t payload_len = hdr->payload_len;

    /* Network byte order (big endian) */
    buf[0]  = (magic >> 24) & 0xFF;
    buf[1]  = (magic >> 16) & 0xFF;
    buf[2]  = (magic >> 8)  & 0xFF;
    buf[3]  = magic & 0xFF;
    buf[4]  = (msg_id >> 24) & 0xFF;
    buf[5]  = (msg_id >> 16) & 0xFF;
    buf[6]  = (msg_id >> 8)  & 0xFF;
    buf[7]  = msg_id & 0xFF;
    buf[8]  = (payload_len >> 24) & 0xFF;
    buf[9]  = (payload_len >> 16) & 0xFF;
    buf[10] = (payload_len >> 8)  & 0xFF;
    buf[11] = payload_len & 0xFF;
    buf[12] = hdr->msg_type;
    buf[13] = hdr->flags;
    buf[14] = (hdr->reserved >> 8) & 0xFF;
    buf[15] = hdr->reserved & 0xFF;

    return (int)sizeof(MsgHeader);
}

int msg_header_deserialize(MsgHeader *hdr, const uint8_t *buf, size_t buf_len)
{
    if (buf_len < sizeof(MsgHeader))
        return -1;

    hdr->magic = ((uint32_t)buf[0] << 24) | ((uint32_t)buf[1] << 16) |
                 ((uint32_t)buf[2] << 8)  | (uint32_t)buf[3];
    hdr->msg_id = ((uint32_t)buf[4] << 24) | ((uint32_t)buf[5] << 16) |
                  ((uint32_t)buf[6] << 8)  | (uint32_t)buf[7];
    hdr->payload_len = ((uint32_t)buf[8] << 24) | ((uint32_t)buf[9] << 16) |
                       ((uint32_t)buf[10] << 8) | (uint32_t)buf[11];
    hdr->msg_type = buf[12];
    hdr->flags = buf[13];
    hdr->reserved = ((uint16_t)buf[14] << 8) | (uint16_t)buf[15];

    if (hdr->magic != DOGAGENT_MAGIC)
        return -1;
    if (hdr->payload_len > DOGAGENT_MAX_MSG)
        return -1;

    return (int)sizeof(MsgHeader);
}
