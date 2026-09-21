#ifndef _LINUX_STDDEF_H
#define _LINUX_STDDEF_H

#include <linux/compiler.h>

#ifdef __KERNEL__

#undef NULL
#define NULL ((void *)0)

