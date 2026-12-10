#include <elf.h>
#include <stdint.h>
#include <stdlib.h>
#include <sys/auxv.h>
#include <sys/syscall.h>

#ifndef N_CALLS
#define N_CALLS 100000ULL
#endif

// Вызов через Linux vDSO
// На Intel при наличии SEP этот путь использует SYSENTER.
static inline long call_vsyscall(uintptr_t entry) {
  register long eax __asm__("eax") = SYS_getpid;

  __asm__ volatile("call *%1"
                   : "+a"(eax)
                   : "m"(entry)
                   : "ecx", "edx", "memory", "cc");

  return eax;
}

int main(void) {
  uintptr_t entry = (uintptr_t)getauxval(AT_SYSINFO);
  if (entry == 0) return 2;
  long result = 0;

  for (uint64_t i = 0; i < N_CALLS; i++) {
    result = call_vsyscall(entry);
  }

  return result < 0 ? 1 : 0;
}
