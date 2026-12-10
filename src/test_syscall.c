#include <stdint.h>
#include <sys/syscall.h>

#ifndef N_CALLS
#define N_CALLS 100000ULL
#endif

static inline long call_syscall(void) {
  register long rax __asm__("rax") = SYS_getpid;
  __asm__ volatile("syscall" : "+a"(rax) : : "rcx", "r11", "memory");
  return rax;
}

int main(void) {
  long result = 0;

  for (uint64_t i = 0; i < N_CALLS; i++) {
    result = call_syscall();
  }

  return result < 0 ? 1 : 0;
}
