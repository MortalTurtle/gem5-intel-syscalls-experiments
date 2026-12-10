#include <elf.h>
#include <stdint.h>
#include <stdlib.h>
#include <sys/auxv.h>
#include <sys/syscall.h>

#ifndef N_CALLS
#define N_CALLS 100000ULL
#endif

static inline long call_int80(void) {
  long result;
  __asm__ volatile("int $0x80"
                   : "=a"(result)
                   : "0"(SYS_getpid)
                   : "memory", "cc");
  return result;
}

int main(void) {
  long result = 0;
  for (uint64_t i = 0; i < N_CALLS; i++) {
    result = call_int80();
  }
  return result < 0 ? 1 : 0;
}
