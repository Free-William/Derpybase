	.text
	.file	"k.c"
	.section	.rodata.cst32,"aM",@progbits,32
	.p2align	5, 0x0                          # -- Begin function derpish
.LCPI0_0:
	.quad	1                               # 0x1
	.quad	2                               # 0x2
	.quad	4                               # 0x4
	.quad	8                               # 0x8
.LCPI0_1:
	.quad	16                              # 0x10
	.quad	32                              # 0x20
	.quad	64                              # 0x40
	.quad	128                             # 0x80
.LCPI0_2:
	.quad	256                             # 0x100
	.quad	512                             # 0x200
	.quad	1024                            # 0x400
	.quad	2048                            # 0x800
.LCPI0_3:
	.quad	4096                            # 0x1000
	.quad	8192                            # 0x2000
	.quad	16384                           # 0x4000
	.quad	32768                           # 0x8000
.LCPI0_4:
	.quad	65536                           # 0x10000
	.quad	131072                          # 0x20000
	.quad	262144                          # 0x40000
	.quad	524288                          # 0x80000
.LCPI0_5:
	.quad	1048576                         # 0x100000
	.quad	2097152                         # 0x200000
	.quad	4194304                         # 0x400000
	.quad	8388608                         # 0x800000
.LCPI0_6:
	.quad	16777216                        # 0x1000000
	.quad	33554432                        # 0x2000000
	.quad	67108864                        # 0x4000000
	.quad	134217728                       # 0x8000000
.LCPI0_7:
	.quad	268435456                       # 0x10000000
	.quad	536870912                       # 0x20000000
	.quad	1073741824                      # 0x40000000
	.quad	2147483648                      # 0x80000000
.LCPI0_8:
	.quad	4294967296                      # 0x100000000
	.quad	8589934592                      # 0x200000000
	.quad	17179869184                     # 0x400000000
	.quad	34359738368                     # 0x800000000
.LCPI0_9:
	.quad	68719476736                     # 0x1000000000
	.quad	137438953472                    # 0x2000000000
	.quad	274877906944                    # 0x4000000000
	.quad	549755813888                    # 0x8000000000
.LCPI0_10:
	.quad	1099511627776                   # 0x10000000000
	.quad	2199023255552                   # 0x20000000000
	.quad	4398046511104                   # 0x40000000000
	.quad	8796093022208                   # 0x80000000000
.LCPI0_11:
	.quad	17592186044416                  # 0x100000000000
	.quad	35184372088832                  # 0x200000000000
	.quad	70368744177664                  # 0x400000000000
	.quad	140737488355328                 # 0x800000000000
.LCPI0_12:
	.quad	281474976710656                 # 0x1000000000000
	.quad	562949953421312                 # 0x2000000000000
	.quad	1125899906842624                # 0x4000000000000
	.quad	2251799813685248                # 0x8000000000000
.LCPI0_13:
	.quad	4503599627370496                # 0x10000000000000
	.quad	9007199254740992                # 0x20000000000000
	.quad	18014398509481984               # 0x40000000000000
	.quad	36028797018963968               # 0x80000000000000
.LCPI0_14:
	.quad	72057594037927936               # 0x100000000000000
	.quad	144115188075855872              # 0x200000000000000
	.quad	288230376151711744              # 0x400000000000000
	.quad	576460752303423488              # 0x800000000000000
.LCPI0_15:
	.quad	1152921504606846976             # 0x1000000000000000
	.quad	2305843009213693952             # 0x2000000000000000
	.quad	4611686018427387904             # 0x4000000000000000
	.quad	-9223372036854775808            # 0x8000000000000000
	.section	.rodata.cst4,"aM",@progbits,4
	.p2align	2, 0x0
.LCPI0_16:
	.long	7                               # 0x7
.LCPI0_17:
	.long	11                              # 0xb
	.text
	.globl	derpish
	.p2align	4, 0x90
	.type	derpish,@function
derpish:                                # @derpish
# %bb.0:
	pushq	%rbp
	pushq	%r15
	pushq	%r14
	pushq	%r13
	pushq	%r12
	pushq	%rbx
	movq	%r9, -32(%rsp)                  # 8-byte Spill
	movq	56(%rsp), %r15
	testq	%r15, %r15
	jle	.LBB0_3
# %bb.1:
	movq	%rcx, %r9
	leaq	-1(%r15), %r10
	shrq	$6, %r10
	leaq	8(,%r10,8), %rax
	movq	%rax, -40(%rsp)                 # 8-byte Spill
	movl	$60, %r14d
	xorl	%ebx, %ebx
	vpxor	%xmm0, %xmm0, %xmm0
	vpbroadcastd	.LCPI0_16(%rip), %xmm17 # xmm17 = [7,7,7,7]
	vpbroadcastd	.LCPI0_17(%rip), %xmm18 # xmm18 = [11,11,11,11]
	.p2align	4, 0x90
.LBB0_2:                                # =>This Inner Loop Header: Depth=1
	vmovdqu	-240(%rdi,%r14,4), %xmm3
	vmovdqu	-224(%rdi,%r14,4), %xmm4
	vmovdqu	-208(%rdi,%r14,4), %xmm2
	vmovdqu	-192(%rdi,%r14,4), %xmm1
	vpcmpgtd	%xmm0, %xmm4, %k1
	vmovdqa	.LCPI0_1(%rip), %ymm9           # ymm9 = [16,32,64,128]
	vmovdqa64	%ymm9, %ymm19 {%k1} {z}
	vpcmpgtd	%xmm0, %xmm3, %k1
	vmovdqa	.LCPI0_0(%rip), %ymm10          # ymm10 = [1,2,4,8]
	vporq	%ymm10, %ymm19, %ymm19 {%k1}
	vpcmpgtd	%xmm0, %xmm2, %k1
	vmovdqa	.LCPI0_2(%rip), %ymm12          # ymm12 = [256,512,1024,2048]
	vporq	%ymm12, %ymm19, %ymm19 {%k1}
	vmovdqa64	%ymm12, %ymm30
	vmovdqu	-176(%rdi,%r14,4), %xmm5
	vpcmpgtd	%xmm0, %xmm1, %k1
	vmovdqa	.LCPI0_3(%rip), %ymm13          # ymm13 = [4096,8192,16384,32768]
	vporq	%ymm13, %ymm19, %ymm19 {%k1}
	vmovdqa64	%ymm13, %ymm31
	vpcmpgtd	%xmm0, %xmm5, %k1
	vmovdqa	.LCPI0_4(%rip), %ymm14          # ymm14 = [65536,131072,262144,524288]
	vporq	%ymm14, %ymm19, %ymm19 {%k1}
	vmovdqu64	-160(%rdi,%r14,4), %xmm22
	vpcmpgtd	%xmm0, %xmm22, %k1
	vmovdqa	.LCPI0_5(%rip), %ymm15          # ymm15 = [1048576,2097152,4194304,8388608]
	vporq	%ymm15, %ymm19, %ymm19 {%k1}
	vmovdqu64	-144(%rdi,%r14,4), %xmm23
	vmovdqu64	-128(%rdi,%r14,4), %xmm24
	vpcmpgtd	%xmm0, %xmm23, %k1
	vmovdqa64	.LCPI0_6(%rip), %ymm16  # ymm16 = [16777216,33554432,67108864,134217728]
	vporq	%ymm16, %ymm19, %ymm19 {%k1}
	vpcmpgtd	%xmm0, %xmm24, %k1
	vmovdqa	.LCPI0_7(%rip), %ymm12          # ymm12 = [268435456,536870912,1073741824,2147483648]
	vporq	%ymm12, %ymm19, %ymm19 {%k1}
	vmovdqu	-112(%rdi,%r14,4), %xmm7
	vpcmpgtd	%xmm0, %xmm7, %k1
	vmovdqa	.LCPI0_8(%rip), %ymm13          # ymm13 = [4294967296,8589934592,17179869184,34359738368]
	vporq	%ymm13, %ymm19, %ymm19 {%k1}
	vmovdqu64	-96(%rdi,%r14,4), %xmm25
	vmovdqu	-80(%rdi,%r14,4), %xmm8
	vpcmpgtd	%xmm0, %xmm25, %k1
	vmovdqa	.LCPI0_9(%rip), %ymm10          # ymm10 = [68719476736,137438953472,274877906944,549755813888]
	vporq	%ymm10, %ymm19, %ymm19 {%k1}
	vpcmpgtd	%xmm0, %xmm8, %k1
	vmovdqa	.LCPI0_10(%rip), %ymm11         # ymm11 = [1099511627776,2199023255552,4398046511104,8796093022208]
	vporq	%ymm11, %ymm19, %ymm19 {%k1}
	vmovdqu64	-64(%rdi,%r14,4), %xmm26
	vpcmpgtd	%xmm0, %xmm26, %k1
	vmovdqa	.LCPI0_11(%rip), %ymm10         # ymm10 = [17592186044416,35184372088832,70368744177664,140737488355328]
	vporq	%ymm10, %ymm19, %ymm19 {%k1}
	vmovdqu64	-48(%rdi,%r14,4), %xmm27
	vmovdqu64	-32(%rdi,%r14,4), %xmm28
	vpcmpgtd	%xmm0, %xmm27, %k1
	vmovdqa64	.LCPI0_12(%rip), %ymm29 # ymm29 = [281474976710656,562949953421312,1125899906842624,2251799813685248]
	vporq	%ymm29, %ymm19, %ymm19 {%k1}
	vpcmpgtd	%xmm0, %xmm28, %k1
	vmovdqa	.LCPI0_13(%rip), %ymm11         # ymm11 = [4503599627370496,9007199254740992,18014398509481984,36028797018963968]
	vporq	%ymm11, %ymm19, %ymm19 {%k1}
	vmovdqu	-16(%rdi,%r14,4), %xmm6
	vpcmpgtd	%xmm0, %xmm6, %k1
	vmovdqa	.LCPI0_14(%rip), %ymm10         # ymm10 = [72057594037927936,144115188075855872,288230376151711744,576460752303423488]
	vporq	%ymm10, %ymm19, %ymm19 {%k1}
	vmovdqu64	(%rdi,%r14,4), %xmm21
	vpcmpgtd	%xmm0, %xmm21, %k1
	vmovdqa	.LCPI0_15(%rip), %ymm10         # ymm10 = [1152921504606846976,2305843009213693952,4611686018427387904,9223372036854775808]
	vporq	%ymm10, %ymm19, %ymm19 {%k1}
	vpcmpgtd	%xmm4, %xmm17, %k1
	vmovdqa64	%ymm9, %ymm20 {%k1} {z}
	vpcmpgtd	%xmm3, %xmm17, %k1
	vmovdqa	.LCPI0_0(%rip), %ymm9           # ymm9 = [1,2,4,8]
	vporq	%ymm9, %ymm20, %ymm20 {%k1}
	vpcmpgtd	%xmm2, %xmm17, %k1
	vporq	%ymm30, %ymm20, %ymm20 {%k1}
	vpcmpgtd	%xmm1, %xmm17, %k1
	vporq	%ymm31, %ymm20, %ymm20 {%k1}
	vpcmpgtd	%xmm5, %xmm17, %k1
	vporq	%ymm14, %ymm20, %ymm20 {%k1}
	vpcmpgtd	%xmm22, %xmm17, %k1
	vporq	%ymm15, %ymm20, %ymm20 {%k1}
	vpcmpgtd	%xmm23, %xmm17, %k1
	vporq	%ymm16, %ymm20, %ymm20 {%k1}
	vpcmpgtd	%xmm24, %xmm17, %k1
	vporq	%ymm12, %ymm20, %ymm20 {%k1}
	vpcmpgtd	%xmm7, %xmm17, %k1
	vporq	%ymm13, %ymm20, %ymm20 {%k1}
	vpcmpgtd	%xmm25, %xmm17, %k1
	vmovdqa	.LCPI0_9(%rip), %ymm3           # ymm3 = [68719476736,137438953472,274877906944,549755813888]
	vporq	%ymm3, %ymm20, %ymm20 {%k1}
	vpcmpgtd	%xmm8, %xmm17, %k1
	vmovdqa	.LCPI0_10(%rip), %ymm2          # ymm2 = [1099511627776,2199023255552,4398046511104,8796093022208]
	vporq	%ymm2, %ymm20, %ymm20 {%k1}
	vpcmpgtd	%xmm26, %xmm17, %k1
	vmovdqa64	.LCPI0_11(%rip), %ymm22 # ymm22 = [17592186044416,35184372088832,70368744177664,140737488355328]
	vporq	%ymm22, %ymm20, %ymm20 {%k1}
	vpcmpgtd	%xmm27, %xmm17, %k1
	vporq	%ymm29, %ymm20, %ymm20 {%k1}
	vpcmpgtd	%xmm28, %xmm17, %k1
	vporq	%ymm11, %ymm20, %ymm20 {%k1}
	vmovdqu	-240(%rdx,%r14,4), %xmm4
	vpcmpgtd	%xmm6, %xmm17, %k1
	vmovdqa	.LCPI0_14(%rip), %ymm8          # ymm8 = [72057594037927936,144115188075855872,288230376151711744,576460752303423488]
	vporq	%ymm8, %ymm20, %ymm20 {%k1}
	vmovdqu	-224(%rdx,%r14,4), %xmm5
	vmovdqu64	-208(%rdx,%r14,4), %xmm23
	vpcmpgtd	%xmm21, %xmm17, %k1
	vporq	%ymm10, %ymm20, %ymm20 {%k1}
	vmovdqu64	-192(%rdx,%r14,4), %xmm25
	vpcmpgtd	%xmm0, %xmm5, %k1
	vmovdqa	.LCPI0_1(%rip), %ymm1           # ymm1 = [16,32,64,128]
	vmovdqa64	%ymm1, %ymm21 {%k1} {z}
	vpcmpgtd	%xmm0, %xmm4, %k1
	vporq	%ymm9, %ymm21, %ymm21 {%k1}
	vpcmpgtd	%xmm0, %xmm23, %k1
	vporq	%ymm30, %ymm21, %ymm21 {%k1}
	vmovdqu	-176(%rdx,%r14,4), %xmm6
	vpcmpgtd	%xmm0, %xmm25, %k1
	vporq	%ymm31, %ymm21, %ymm21 {%k1}
	vpcmpgtd	%xmm0, %xmm6, %k1
	vporq	%ymm14, %ymm21, %ymm21 {%k1}
	vmovdqu64	-160(%rdx,%r14,4), %xmm28
	vpcmpgtd	%xmm0, %xmm28, %k1
	vporq	%ymm15, %ymm21, %ymm21 {%k1}
	vmovdqu64	-144(%rdx,%r14,4), %xmm30
	vmovdqu	-128(%rdx,%r14,4), %xmm7
	vpcmpgtd	%xmm0, %xmm30, %k1
	vporq	%ymm16, %ymm21, %ymm21 {%k1}
	vpcmpgtd	%xmm0, %xmm7, %k1
	vporq	%ymm12, %ymm21, %ymm21 {%k1}
	vmovdqu64	-112(%rdx,%r14,4), %xmm24
	vpcmpgtd	%xmm0, %xmm24, %k1
	vporq	%ymm13, %ymm21, %ymm21 {%k1}
	vmovdqu64	-96(%rdx,%r14,4), %xmm26
	vmovdqu64	-80(%rdx,%r14,4), %xmm29
	vpcmpgtd	%xmm0, %xmm26, %k1
	vporq	%ymm3, %ymm21, %ymm21 {%k1}
	vpcmpgtd	%xmm0, %xmm29, %k1
	vporq	%ymm2, %ymm21, %ymm21 {%k1}
	vmovdqa	%ymm2, %ymm13
	vmovdqu	-64(%rdx,%r14,4), %xmm3
	vpcmpgtd	%xmm0, %xmm3, %k1
	vporq	%ymm22, %ymm21, %ymm21 {%k1}
	vmovdqa64	%ymm22, %ymm2
	vmovdqu	-48(%rdx,%r14,4), %xmm14
	vmovdqu64	-32(%rdx,%r14,4), %xmm27
	vpcmpgtd	%xmm0, %xmm14, %k1
	vmovdqa	.LCPI0_12(%rip), %ymm9          # ymm9 = [281474976710656,562949953421312,1125899906842624,2251799813685248]
	vporq	%ymm9, %ymm21, %ymm21 {%k1}
	vpcmpgtd	%xmm0, %xmm27, %k1
	vporq	%ymm11, %ymm21, %ymm21 {%k1}
	vmovdqu64	-16(%rdx,%r14,4), %xmm31
	vpcmpgtd	%xmm0, %xmm31, %k1
	vporq	%ymm8, %ymm21, %ymm21 {%k1}
	vmovdqu	(%rdx,%r14,4), %xmm8
	vpcmpgtd	%xmm0, %xmm8, %k1
	vporq	%ymm10, %ymm21, %ymm21 {%k1}
	vpcmpgtd	%xmm5, %xmm18, %k1
	vmovdqa64	%ymm1, %ymm22 {%k1} {z}
	vpcmpgtd	%xmm4, %xmm18, %k1
	vporq	.LCPI0_0(%rip), %ymm22, %ymm22 {%k1}
	vpcmpgtd	%xmm23, %xmm18, %k1
	vporq	.LCPI0_2(%rip), %ymm22, %ymm22 {%k1}
	vpcmpgtd	%xmm25, %xmm18, %k1
	vporq	.LCPI0_3(%rip), %ymm22, %ymm22 {%k1}
	vpcmpgtd	%xmm6, %xmm18, %k1
	vporq	.LCPI0_4(%rip), %ymm22, %ymm22 {%k1}
	vpcmpgtd	%xmm28, %xmm18, %k1
	vporq	%ymm15, %ymm22, %ymm22 {%k1}
	vpcmpgtd	%xmm30, %xmm18, %k1
	vporq	%ymm16, %ymm22, %ymm22 {%k1}
	vpcmpgtd	%xmm7, %xmm18, %k1
	vporq	%ymm12, %ymm22, %ymm22 {%k1}
	vmovups	(%r8,%r14,4), %xmm1
	vmovaps	%xmm1, -56(%rsp)                # 16-byte Spill
	vpcmpgtd	%xmm24, %xmm18, %k1
	vmovdqa64	.LCPI0_8(%rip), %ymm23  # ymm23 = [4294967296,8589934592,17179869184,34359738368]
	vporq	%ymm23, %ymm22, %ymm22 {%k1}
	vmovups	-16(%r8,%r14,4), %xmm1
	vmovaps	%xmm1, -24(%rsp)                # 16-byte Spill
	vmovdqu64	-32(%r8,%r14,4), %xmm25
	vpcmpgtd	%xmm26, %xmm18, %k1
	vmovdqa	.LCPI0_9(%rip), %ymm15          # ymm15 = [68719476736,137438953472,274877906944,549755813888]
	vporq	%ymm15, %ymm22, %ymm22 {%k1}
	vmovdqu64	-48(%r8,%r14,4), %xmm26
	vmovdqu64	-64(%r8,%r14,4), %xmm28
	vpcmpgtd	%xmm29, %xmm18, %k1
	vporq	%ymm13, %ymm22, %ymm22 {%k1}
	vmovdqu64	-80(%r8,%r14,4), %xmm29
	vmovdqu64	-96(%r8,%r14,4), %xmm30
	vpcmpgtd	%xmm3, %xmm18, %k1
	vporq	%ymm2, %ymm22, %ymm22 {%k1}
	vmovdqu	-112(%r8,%r14,4), %xmm12
	vmovdqu	-128(%r8,%r14,4), %xmm11
	vpcmpgtd	%xmm14, %xmm18, %k1
	vmovdqa64	%ymm9, %ymm16
	vporq	%ymm9, %ymm22, %ymm22 {%k1}
	vmovdqu	-144(%r8,%r14,4), %xmm4
	vmovdqu	-160(%r8,%r14,4), %xmm5
	vpcmpgtd	%xmm27, %xmm18, %k1
	vmovdqa	.LCPI0_13(%rip), %ymm14         # ymm14 = [4503599627370496,9007199254740992,18014398509481984,36028797018963968]
	vporq	%ymm14, %ymm22, %ymm22 {%k1}
	vmovdqu	-176(%r8,%r14,4), %xmm6
	vmovdqu	-240(%r8,%r14,4), %xmm7
	vpcmpgtd	%xmm31, %xmm18, %k1
	vmovdqa	.LCPI0_14(%rip), %ymm1          # ymm1 = [72057594037927936,144115188075855872,288230376151711744,576460752303423488]
	vporq	%ymm1, %ymm22, %ymm22 {%k1}
	vmovdqu	-224(%r8,%r14,4), %xmm9
	vmovdqu64	-208(%r8,%r14,4), %xmm31
	vpcmpgtd	%xmm8, %xmm18, %k1
	vporq	%ymm10, %ymm22, %ymm22 {%k1}
	vmovdqu	-192(%r8,%r14,4), %xmm8
	vpcmpgtd	%xmm0, %xmm9, %k1
	vmovdqa64	.LCPI0_1(%rip), %ymm24  # ymm24 = [16,32,64,128]
	vmovdqa64	%ymm24, %ymm27 {%k1} {z}
	vpcmpgtd	%xmm0, %xmm7, %k1
	vmovdqa	.LCPI0_0(%rip), %ymm3           # ymm3 = [1,2,4,8]
	vporq	%ymm3, %ymm27, %ymm27 {%k1}
	vpcmpgtd	%xmm0, %xmm31, %k1
	vmovdqa	.LCPI0_2(%rip), %ymm3           # ymm3 = [256,512,1024,2048]
	vporq	%ymm3, %ymm27, %ymm27 {%k1}
	vpcmpgtd	%xmm0, %xmm8, %k1
	vmovdqa	.LCPI0_3(%rip), %ymm3           # ymm3 = [4096,8192,16384,32768]
	vporq	%ymm3, %ymm27, %ymm27 {%k1}
	vpcmpgtd	%xmm0, %xmm6, %k1
	vporq	.LCPI0_4(%rip), %ymm27, %ymm27 {%k1}
	vpcmpgtd	%xmm0, %xmm5, %k1
	vmovdqa	.LCPI0_5(%rip), %ymm3           # ymm3 = [1048576,2097152,4194304,8388608]
	vporq	%ymm3, %ymm27, %ymm27 {%k1}
	vpcmpgtd	%xmm0, %xmm4, %k1
	vporq	.LCPI0_6(%rip), %ymm27, %ymm27 {%k1}
	vpcmpgtd	%xmm0, %xmm11, %k1
	vmovdqa	.LCPI0_7(%rip), %ymm3           # ymm3 = [268435456,536870912,1073741824,2147483648]
	vporq	%ymm3, %ymm27, %ymm27 {%k1}
	vpcmpgtd	%xmm0, %xmm12, %k1
	vporq	%ymm23, %ymm27, %ymm27 {%k1}
	vpcmpgtd	%xmm0, %xmm30, %k1
	vporq	%ymm15, %ymm27, %ymm27 {%k1}
	vmovdqa64	%ymm15, %ymm23
	vpcmpgtd	%xmm0, %xmm29, %k1
	vporq	%ymm13, %ymm27, %ymm27 {%k1}
	vpcmpgtd	%xmm0, %xmm28, %k1
	vporq	%ymm2, %ymm27, %ymm27 {%k1}
	vpcmpgtd	%xmm0, %xmm26, %k1
	vporq	%ymm16, %ymm27, %ymm27 {%k1}
	vpcmpgtd	%xmm0, %xmm25, %k1
	vporq	%ymm14, %ymm27, %ymm27 {%k1}
	vmovdqa	-24(%rsp), %xmm3                # 16-byte Reload
	vpcmpgtd	%xmm0, %xmm3, %k1
	vporq	%ymm1, %ymm27, %ymm27 {%k1}
	vmovdqa	%ymm1, %ymm15
	vmovdqa	-56(%rsp), %xmm2                # 16-byte Reload
	vpcmpgtd	%xmm0, %xmm2, %k1
	vporq	%ymm10, %ymm27, %ymm27 {%k1}
	vpcmpgtd	%xmm9, %xmm18, %k1
	vmovdqa64	%ymm24, %ymm1 {%k1} {z}
	vpcmpgtd	%xmm7, %xmm18, %k1
	vporq	.LCPI0_0(%rip), %ymm1, %ymm1 {%k1}
	vpcmpgtd	%xmm31, %xmm18, %k1
	vporq	.LCPI0_2(%rip), %ymm1, %ymm1 {%k1}
	vpcmpgtd	%xmm8, %xmm18, %k1
	vporq	.LCPI0_3(%rip), %ymm1, %ymm1 {%k1}
	vpcmpgtd	%xmm6, %xmm18, %k1
	vporq	.LCPI0_4(%rip), %ymm1, %ymm1 {%k1}
	vpcmpgtd	%xmm5, %xmm18, %k1
	vporq	.LCPI0_5(%rip), %ymm1, %ymm1 {%k1}
	vpcmpgtd	%xmm4, %xmm18, %k1
	vporq	.LCPI0_6(%rip), %ymm1, %ymm1 {%k1}
	vpcmpgtd	%xmm11, %xmm18, %k1
	vporq	.LCPI0_7(%rip), %ymm1, %ymm1 {%k1}
	vpcmpgtd	%xmm12, %xmm18, %k1
	vporq	.LCPI0_8(%rip), %ymm1, %ymm1 {%k1}
	vpcmpgtd	%xmm30, %xmm18, %k1
	vporq	%ymm23, %ymm1, %ymm1 {%k1}
	vpcmpgtd	%xmm29, %xmm18, %k1
	vporq	%ymm13, %ymm1, %ymm1 {%k1}
	vpcmpgtd	%xmm28, %xmm18, %k1
	vporq	.LCPI0_11(%rip), %ymm1, %ymm1 {%k1}
	vpcmpgtd	%xmm26, %xmm18, %k1
	vporq	%ymm16, %ymm1, %ymm1 {%k1}
	vpcmpgtd	%xmm25, %xmm18, %k1
	vporq	%ymm14, %ymm1, %ymm1 {%k1}
	vpcmpgtd	%xmm3, %xmm18, %k1
	vporq	%ymm15, %ymm1, %ymm1 {%k1}
	vpcmpgtd	%xmm2, %xmm18, %k1
	vporq	%ymm10, %ymm1, %ymm1 {%k1}
	vextracti32x4	$1, %ymm19, %xmm2
	vporq	%xmm2, %xmm19, %xmm2
	vpshufd	$238, %xmm2, %xmm3              # xmm3 = xmm2[2,3,2,3]
	vpor	%xmm3, %xmm2, %xmm2
	vmovq	%xmm2, -56(%rsp)                # 8-byte Folded Spill
	vextracti32x4	$1, %ymm20, %xmm2
	vporq	%xmm2, %xmm20, %xmm2
	vpshufd	$238, %xmm2, %xmm3              # xmm3 = xmm2[2,3,2,3]
	vpor	%xmm3, %xmm2, %xmm2
	vmovq	%xmm2, %r13
	vextracti32x4	$1, %ymm21, %xmm2
	vporq	%xmm2, %xmm21, %xmm2
	vpshufd	$238, %xmm2, %xmm3              # xmm3 = xmm2[2,3,2,3]
	vpor	%xmm3, %xmm2, %xmm2
	vextracti32x4	$1, %ymm22, %xmm3
	vporq	%xmm3, %xmm22, %xmm3
	vmovq	%xmm2, %r12
	vpshufd	$238, %xmm3, %xmm2              # xmm2 = xmm3[2,3,2,3]
	vpor	%xmm2, %xmm3, %xmm2
	vmovq	%xmm2, %rbp
	vextracti32x4	$1, %ymm27, %xmm2
	vporq	%xmm2, %xmm27, %xmm2
	vpshufd	$238, %xmm2, %xmm3              # xmm3 = xmm2[2,3,2,3]
	vpor	%xmm3, %xmm2, %xmm2
	vextracti128	$1, %ymm1, %xmm3
	vpor	%xmm3, %xmm1, %xmm1
	vpshufd	$238, %xmm1, %xmm3              # xmm3 = xmm1[2,3,2,3]
	vpor	%xmm3, %xmm1, %xmm1
	vmovq	%xmm2, %rcx
	vmovq	%xmm1, %r10
	cmpq	$64, %r15
	movq	$-1, %rax
	shlxq	%r15, %rax, %r11
	notq	%r11
	cmovgeq	%rax, %r11
	andq	-56(%rsp), %r13                 # 8-byte Folded Reload
	andq	%r12, %rbp
	movq	-32(%rsp), %rax                 # 8-byte Reload
	movq	(%r9,%rbx), %r12
	andq	%r11, %r12
	andq	(%rsi,%rbx), %r11
	andq	%rcx, %r10
	movq	(%rax,%rbx), %rax
	andq	%r11, %r13
	andq	%r12, %rbp
	andq	%rax, %r10
	andq	%r13, %r10
	xorq	%rbp, %r12
	andq	%rbp, %r10
	andq	%rax, %rbp
	orq	%rbp, %r12
	andq	%r13, %r12
	xorq	%r13, %r11
	orq	%r12, %r11
	movq	72(%rsp), %rax
	movq	%r11, (%rax,%rbx)
	movq	64(%rsp), %rax
	movq	%r10, (%rax,%rbx)
	addq	$-64, %r15
	addq	$64, %r14
	addq	$8, %rbx
	cmpq	%rbx, -40(%rsp)                 # 8-byte Folded Reload
	jne	.LBB0_2
.LBB0_3:
	popq	%rbx
	popq	%r12
	popq	%r13
	popq	%r14
	popq	%r15
	popq	%rbp
	vzeroupper
	retq
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        # -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
