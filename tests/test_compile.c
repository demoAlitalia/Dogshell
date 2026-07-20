/*
 * Simple compile test for DogAgent
 * Tests that headers and basic structures compile correctly
 */

#include <stdio.h>
#include <string.h>
#include <stdint.h>

/* Include protocol header directly */
#include "protocol.h"

int main(void)
{
    printf("=== DogAgent Compile Test ===\n\n");

    /* Test protocol constants */
    printf("Magic: 0x%08X (expected 0x574F4F46)\n", DOGAGENT_MAGIC);
    printf("Version: %d\n", DOGAGENT_VERSION);
    printf("Max message: %d bytes\n", DOGAGENT_MAX_MSG);
    printf("Discover port: %d\n", DOGAGENT_PORT_DISCOVER);
    printf("TCP port: %d\n", DOGAGENT_PORT_TCP);

    /* Test message types */
    printf("\nMessage Types:\n");
    printf("  HEARTBEAT:       0x%02X\n", MSG_HEARTBEAT);
    printf("  BIND_REQUEST:    0x%02X\n", MSG_BIND_REQUEST);
    printf("  BIND_ACCEPT:     0x%02X\n", MSG_BIND_ACCEPT);
    printf("  COMMAND:         0x%02X\n", MSG_COMMAND);
    printf("  COMMAND_RESULT:  0x%02X\n", MSG_COMMAND_RESULT);
    printf("  STATUS_REQUEST:  0x%02X\n", MSG_STATUS_REQUEST);
    printf("  WOOF_BROADCAST:  0x%02X\n", MSG_WOOF_BROADCAST);

    /* Test header structure */
    MsgHeader hdr;
    memset(&hdr, 0, sizeof(hdr));
    hdr.magic = DOGAGENT_MAGIC;
    hdr.msg_id = 0x12345678;
    hdr.payload_len = 1024;
    hdr.msg_type = MSG_COMMAND;
    hdr.flags = 0x01;

    printf("\nHeader structure size: %zu bytes\n", sizeof(MsgHeader));

    /* Test serialization */
    uint8_t buf[16];
    int ret = msg_header_serialize(&hdr, buf, sizeof(buf));
    printf("Serialize result: %d\n", ret);

    /* Test deserialization */
    MsgHeader hdr2;
    ret = msg_header_deserialize(&hdr2, buf, sizeof(buf));
    printf("Deserialize result: %d\n", ret);

    if (ret == 16) {
        printf("Magic check: 0x%08X\n", hdr2.magic);
        printf("Msg ID: 0x%08X\n", hdr2.msg_id);
        printf("Payload len: %u\n", hdr2.payload_len);
        printf("Msg type: 0x%02X\n", hdr2.msg_type);
    }

    printf("\n=== Compile Test Passed! ===\n");
    return 0;
}
