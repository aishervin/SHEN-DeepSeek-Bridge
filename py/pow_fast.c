/* ☬Exclusive SHΞN™ made — SHΞЯVIN™ | SHΞN™
 * Trademark notice: SHΞN™ and SHΞЯVIN™ are trademarks of the author.
 * DeepSeekHashV1 = SHA3-256 with Keccak-f[1600] round 0 skipped.
   Compiled as a tiny shared library and called from pow.py via ctypes. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define ROTL64(x, n) (((n) == 0) ? (x) : (((x) << (n)) | ((x) >> (64 - (n)))))

static void keccak23(uint64_t s[25], const int *PI, const int *ROTL, const uint64_t *IOTA) {
    for (int round = 1; round < 24; round++) {
        uint64_t c[5], d[5];
        for (int i = 0; i < 5; i++)
            c[i] = s[i] ^ s[i+5] ^ s[i+10] ^ s[i+15] ^ s[i+20];
        for (int i = 0; i < 5; i++)
            d[i] = ROTL64(c[(i+1)%5], 1) ^ c[(i+4)%5];
        for (int i = 0; i < 5; i++)
            for (int y = 0; y < 25; y += 5) s[y+i] ^= d[i];

        uint64_t cur = s[1];
        for (int t = 0; t < 24; t++) {
            uint64_t tmp = ROTL64(cur, ROTL[t]);
            int lane = PI[t] / 2;
            cur = s[lane];
            s[lane] = tmp;
        }

        for (int r = 0; r < 25; r += 5) {
            uint64_t b0=s[r], b1=s[r+1], b2=s[r+2], b3=s[r+3], b4=s[r+4];
            s[r]   ^= ~b1 & b2;
            s[r+1] ^= ~b2 & b3;
            s[r+2] ^= ~b3 & b4;
            s[r+3] ^= ~b4 & b0;
            s[r+4] ^= ~b0 & b1;
        }
        s[0] ^= IOTA[round];
    }
}

/* Debug helper: hash(prefix || nonce) -> 32 bytes. */
void dsh_hash(const uint8_t *prefix, int prefix_len, const char *nonce, uint8_t out[32],
              const int *PI, const int *ROTL, const uint64_t *IOTA) {
    uint64_t s[25] = {0};
    uint8_t *b = (uint8_t *)s;
    for (int i = 0; i < prefix_len; i++) b[i] = prefix[i];
    int pos = prefix_len;
    for (int i = 0; nonce[i]; i++) {
        b[pos++] = (uint8_t)nonce[i];
        if (pos == 136) { keccak23(s, PI, ROTL, IOTA); pos = 0; }
    }
    b[pos] ^= 0x06;
    b[135] ^= 0x80;
    keccak23(s, PI, ROTL, IOTA);
    memcpy(out, b, 32);
}

/* Returns nonce, or -1 when not found within `difficulty`. */
int dsh_solve(const uint8_t *target, const uint8_t *prefix, int prefix_len,
              int difficulty, const int *PI, const int *ROTL, const uint64_t *IOTA) {
    uint64_t snap[25] = {0};
    uint8_t *sb = (uint8_t *)snap;
    for (int i = 0; i < prefix_len; i++) sb[i] = prefix[i];
    int pos = prefix_len;

    uint64_t work[25];
    uint8_t *wb = (uint8_t *)work;
    char digits[32];

    for (int nonce = 0; nonce < difficulty; nonce++) {
        memcpy(work, snap, sizeof(work));
        int p = pos;
        int n = snprintf(digits, sizeof(digits), "%d", nonce);
        for (int i = 0; i < n; i++) {
            wb[p++] = (uint8_t)digits[i];
            if (p == 136) { keccak23(work, PI, ROTL, IOTA); p = 0; }
        }
        wb[p] ^= 0x06;
        wb[135] ^= 0x80;
        keccak23(work, PI, ROTL, IOTA);
        if (memcmp(wb, target, 32) == 0) return nonce;
    }
    return -1;
}
