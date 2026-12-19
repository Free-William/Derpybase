	.text
	.file	"k.c"
	.section	.rodata.cst4,"aM",@progbits,4
	.p2align	2, 0x0                          # -- Begin function derpish
.LCPI0_0:
	.long	2                               # 0x2
	.section	.rodata.cst32,"aM",@progbits,32
	.p2align	5, 0x0
.LCPI0_1:
	.quad	16                              # 0x10
	.quad	32                              # 0x20
	.quad	64                              # 0x40
	.quad	128                             # 0x80
.LCPI0_2:
	.quad	1                               # 0x1
	.quad	2                               # 0x2
	.quad	4                               # 0x4
	.quad	8                               # 0x8
.LCPI0_3:
	.quad	256                             # 0x100
	.quad	512                             # 0x200
	.quad	1024                            # 0x400
	.quad	2048                            # 0x800
.LCPI0_4:
	.quad	4096                            # 0x1000
	.quad	8192                            # 0x2000
	.quad	16384                           # 0x4000
	.quad	32768                           # 0x8000
.LCPI0_5:
	.quad	65536                           # 0x10000
	.quad	131072                          # 0x20000
	.quad	262144                          # 0x40000
	.quad	524288                          # 0x80000
.LCPI0_6:
	.quad	1048576                         # 0x100000
	.quad	2097152                         # 0x200000
	.quad	4194304                         # 0x400000
	.quad	8388608                         # 0x800000
.LCPI0_7:
	.quad	16777216                        # 0x1000000
	.quad	33554432                        # 0x2000000
	.quad	67108864                        # 0x4000000
	.quad	134217728                       # 0x8000000
.LCPI0_8:
	.quad	268435456                       # 0x10000000
	.quad	536870912                       # 0x20000000
	.quad	1073741824                      # 0x40000000
	.quad	2147483648                      # 0x80000000
.LCPI0_9:
	.quad	4294967296                      # 0x100000000
	.quad	8589934592                      # 0x200000000
	.quad	17179869184                     # 0x400000000
	.quad	34359738368                     # 0x800000000
.LCPI0_10:
	.quad	68719476736                     # 0x1000000000
	.quad	137438953472                    # 0x2000000000
	.quad	274877906944                    # 0x4000000000
	.quad	549755813888                    # 0x8000000000
.LCPI0_11:
	.quad	1099511627776                   # 0x10000000000
	.quad	2199023255552                   # 0x20000000000
	.quad	4398046511104                   # 0x40000000000
	.quad	8796093022208                   # 0x80000000000
.LCPI0_12:
	.quad	17592186044416                  # 0x100000000000
	.quad	35184372088832                  # 0x200000000000
	.quad	70368744177664                  # 0x400000000000
	.quad	140737488355328                 # 0x800000000000
.LCPI0_13:
	.quad	281474976710656                 # 0x1000000000000
	.quad	562949953421312                 # 0x2000000000000
	.quad	1125899906842624                # 0x4000000000000
	.quad	2251799813685248                # 0x8000000000000
.LCPI0_14:
	.quad	4503599627370496                # 0x10000000000000
	.quad	9007199254740992                # 0x20000000000000
	.quad	18014398509481984               # 0x40000000000000
	.quad	36028797018963968               # 0x80000000000000
.LCPI0_15:
	.quad	72057594037927936               # 0x100000000000000
	.quad	144115188075855872              # 0x200000000000000
	.quad	288230376151711744              # 0x400000000000000
	.quad	576460752303423488              # 0x800000000000000
.LCPI0_16:
	.quad	1152921504606846976             # 0x1000000000000000
	.quad	2305843009213693952             # 0x2000000000000000
	.quad	4611686018427387904             # 0x4000000000000000
	.quad	-9223372036854775808            # 0x8000000000000000
	.text
	.globl	derpish
	.p2align	4, 0x90
	.type	derpish,@function
derpish:                                # @derpish
# %bb.0:
	testq	%rdx, %rdx
	jle	.LBB0_4
# %bb.1:
	pushq	%rbx
	leaq	-1(%rdx), %rax
	shrq	$6, %rax
	addq	$240, %rdi
	incq	%rax
	xorl	%r9d, %r9d
	movq	$-1, %r10
	vpcmpeqd	%xmm0, %xmm0, %xmm0
	vpbroadcastd	.LCPI0_0(%rip), %xmm1   # xmm1 = [2,2,2,2]
	vmovdqa	.LCPI0_2(%rip), %ymm2           # ymm2 = [1,2,4,8]
	vmovdqa	.LCPI0_3(%rip), %ymm3           # ymm3 = [256,512,1024,2048]
	vmovdqa	.LCPI0_4(%rip), %ymm4           # ymm4 = [4096,8192,16384,32768]
	vmovdqa	.LCPI0_5(%rip), %ymm5           # ymm5 = [65536,131072,262144,524288]
	vmovdqa	.LCPI0_6(%rip), %ymm6           # ymm6 = [1048576,2097152,4194304,8388608]
	vmovdqa	.LCPI0_7(%rip), %ymm7           # ymm7 = [16777216,33554432,67108864,134217728]
	vmovdqa	.LCPI0_8(%rip), %ymm8           # ymm8 = [268435456,536870912,1073741824,2147483648]
	vmovdqa	.LCPI0_9(%rip), %ymm9           # ymm9 = [4294967296,8589934592,17179869184,34359738368]
	vmovdqa	.LCPI0_10(%rip), %ymm10         # ymm10 = [68719476736,137438953472,274877906944,549755813888]
	vmovdqa	.LCPI0_11(%rip), %ymm11         # ymm11 = [1099511627776,2199023255552,4398046511104,8796093022208]
	vmovdqa	.LCPI0_12(%rip), %ymm12         # ymm12 = [17592186044416,35184372088832,70368744177664,140737488355328]
	vmovdqa	.LCPI0_13(%rip), %ymm13         # ymm13 = [281474976710656,562949953421312,1125899906842624,2251799813685248]
	vmovdqa	.LCPI0_14(%rip), %ymm14         # ymm14 = [4503599627370496,9007199254740992,18014398509481984,36028797018963968]
	vmovdqa	.LCPI0_15(%rip), %ymm15         # ymm15 = [72057594037927936,144115188075855872,288230376151711744,576460752303423488]
	vmovdqa64	.LCPI0_16(%rip), %ymm16 # ymm16 = [1152921504606846976,2305843009213693952,4611686018427387904,9223372036854775808]
	.p2align	4, 0x90
.LBB0_2:                                # =>This Inner Loop Header: Depth=1
	shlxq	%rdx, %r10, %r11
	notq	%r11
	vpaddd	-240(%rdi), %xmm0, %xmm17
	vpcmpltud	%xmm1, %xmm17, %k1
	vpaddd	-224(%rdi), %xmm0, %xmm17
	vpcmpltud	%xmm1, %xmm17, %k2
	vmovdqa64	.LCPI0_1(%rip), %ymm17 {%k2} {z}
	vporq	%ymm2, %ymm17, %ymm17 {%k1}
	vpaddd	-208(%rdi), %xmm0, %xmm18
	vpcmpltud	%xmm1, %xmm18, %k1
	vpaddd	-192(%rdi), %xmm0, %xmm18
	vporq	%ymm3, %ymm17, %ymm17 {%k1}
	vpcmpltud	%xmm1, %xmm18, %k1
	vporq	%ymm4, %ymm17, %ymm17 {%k1}
	vpaddd	-176(%rdi), %xmm0, %xmm18
	vpcmpltud	%xmm1, %xmm18, %k1
	vporq	%ymm5, %ymm17, %ymm17 {%k1}
	vpaddd	-160(%rdi), %xmm0, %xmm18
	vpcmpltud	%xmm1, %xmm18, %k1
	vpaddd	-144(%rdi), %xmm0, %xmm18
	vporq	%ymm6, %ymm17, %ymm17 {%k1}
	vpcmpltud	%xmm1, %xmm18, %k1
	vporq	%ymm7, %ymm17, %ymm17 {%k1}
	vpaddd	-128(%rdi), %xmm0, %xmm18
	vpcmpltud	%xmm1, %xmm18, %k1
	vporq	%ymm8, %ymm17, %ymm17 {%k1}
	vpaddd	-112(%rdi), %xmm0, %xmm18
	vpcmpltud	%xmm1, %xmm18, %k1
	vpaddd	-96(%rdi), %xmm0, %xmm18
	vporq	%ymm9, %ymm17, %ymm17 {%k1}
	vpcmpltud	%xmm1, %xmm18, %k1
	vporq	%ymm10, %ymm17, %ymm17 {%k1}
	vpaddd	-80(%rdi), %xmm0, %xmm18
	vpcmpltud	%xmm1, %xmm18, %k1
	vporq	%ymm11, %ymm17, %ymm17 {%k1}
	vpaddd	-64(%rdi), %xmm0, %xmm18
	vpcmpltud	%xmm1, %xmm18, %k1
	vpaddd	-48(%rdi), %xmm0, %xmm18
	vporq	%ymm12, %ymm17, %ymm17 {%k1}
	vpcmpltud	%xmm1, %xmm18, %k1
	vporq	%ymm13, %ymm17, %ymm17 {%k1}
	vpaddd	-32(%rdi), %xmm0, %xmm18
	vpcmpltud	%xmm1, %xmm18, %k1
	vporq	%ymm14, %ymm17, %ymm17 {%k1}
	vpaddd	-16(%rdi), %xmm0, %xmm18
	vpcmpltud	%xmm1, %xmm18, %k1
	vpaddd	(%rdi), %xmm0, %xmm18
	vporq	%ymm15, %ymm17, %ymm17 {%k1}
	vpcmpltud	%xmm1, %xmm18, %k1
	vporq	%ymm16, %ymm17, %ymm17 {%k1}
	vextracti32x4	$1, %ymm17, %xmm18
	vporq	%xmm18, %xmm17, %xmm17
	vpshufd	$238, %xmm17, %xmm18            # xmm18 = xmm17[2,3,2,3]
	vporq	%xmm18, %xmm17, %xmm17
	vmovq	%xmm17, %rbx
	cmpq	$64, %rdx
	cmovgeq	%r10, %r11
	andq	(%rsi,%r9,8), %rbx
	andq	%r11, %rbx
	movq	%r11, (%r8,%r9,8)
	movq	%rbx, (%rcx,%r9,8)
	incq	%r9
	addq	$256, %rdi                      # imm = 0x100
	addq	$-64, %rdx
	cmpq	%r9, %rax
	jne	.LBB0_2
# %bb.3:
	popq	%rbx
.LBB0_4:
	vzeroupper
	retq
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        # -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
