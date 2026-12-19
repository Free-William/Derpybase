	.file	"k.c"
	.text
	.p2align 4
	.globl	derpish
	.type	derpish, @function
derpish:
	endbr64
	pushq	%r15
	pushq	%r14
	pushq	%r13
	pushq	%r12
	pushq	%rbp
	pushq	%rbx
	subq	$1584, %rsp
	movq	%rcx, 24(%rsp)
	movq	1672(%rsp), %rcx
	movq	%rsi, 16(%rsp)
	movq	%r9, 32(%rsp)
	testq	%rcx, %rcx
	jle	.L1
	movq	1696(%rsp), %rbx
	movq	%rdx, %rax
	leaq	-1(%rcx), %rdx
	movq	%r8, %rsi
	shrq	$6, %rdx
	movq	%rcx, -80(%rsp)
	movq	1640(%rsp), %r13
	leaq	296(%rsp), %r12
	movq	$0, -112(%rsp)
	movq	1656(%rsp), %r14
	leaq	552(%rsp), %rbp
	leaq	808(%rsp), %r9
	movq	%rbx, -72(%rsp)
	movdqa	.LC0(%rip), %xmm1
	leaq	1(%rdx), %rbx
	leaq	1064(%rsp), %r8
	movq	%rdi, -64(%rsp)
	movl	$2, %r11d
	leaq	40(%rsp), %rdi
	movdqa	.LC1(%rip), %xmm15
	movq	%rbx, 8(%rsp)
	movl	$3, %r10d
	movq	%r13, %r15
	leaq	1320(%rsp), %rbx
	.p2align 4,,10
	.p2align 3
.L11:
	movq	-80(%rsp), %r13
	movl	$1, %edx
	movdqu	32(%rax), %xmm10
	movdqu	16(%rax), %xmm11
	movdqu	48(%rax), %xmm9
	movl	%r13d, %ecx
	movdqu	16(%rsi), %xmm6
	movdqu	32(%rsi), %xmm5
	salq	%cl, %rdx
	movq	$-1, %rcx
	movdqu	64(%rax), %xmm8
	subq	$1, %rdx
	cmpq	$64, %r13
	movq	-112(%rsp), %r13
	cmovl	%rdx, %rcx
	movq	16(%rsp), %rdx
	movq	%rcx, -88(%rsp)
	movq	24(%rsp), %rcx
	movq	(%rdx,%r13,8), %rdx
	andq	(%rcx,%r13,8), %rdx
	movq	32(%rsp), %rcx
	andq	(%rcx,%r13,8), %rdx
	movq	-88(%rsp), %rcx
	andq	%rcx, %rdx
	movq	%rdx, -88(%rsp)
	movq	-64(%rsp), %rdx
	movdqu	32(%rdx), %xmm7
	movdqu	16(%rdx), %xmm4
	movdqu	48(%rdx), %xmm3
	paddd	%xmm7, %xmm10
	movdqu	48(%rsi), %xmm7
	paddd	%xmm4, %xmm11
	movdqu	64(%rdx), %xmm4
	paddd	%xmm3, %xmm9
	paddd	%xmm6, %xmm11
	movdqu	64(%rsi), %xmm3
	movdqu	80(%rdx), %xmm6
	paddd	%xmm7, %xmm9
	movdqu	80(%rax), %xmm7
	paddd	%xmm5, %xmm10
	movdqu	80(%rsi), %xmm5
	paddd	%xmm4, %xmm8
	paddd	%xmm3, %xmm8
	paddd	%xmm6, %xmm7
	movdqu	96(%rdx), %xmm3
	movdqu	96(%rax), %xmm6
	paddd	%xmm5, %xmm7
	movdqu	96(%rsi), %xmm5
	paddd	%xmm3, %xmm6
	movdqu	112(%rdx), %xmm3
	paddd	%xmm5, %xmm6
	movdqu	112(%rax), %xmm5
	paddd	%xmm3, %xmm5
	movdqu	112(%rsi), %xmm3
	movdqu	128(%rdx), %xmm4
	movdqu	144(%rdx), %xmm2
	movdqu	160(%rsi), %xmm0
	movaps	%xmm4, -104(%rsp)
	paddd	%xmm3, %xmm5
	movdqu	128(%rax), %xmm4
	movdqu	128(%rsi), %xmm3
	movdqu	176(%rsi), %xmm14
	paddd	-104(%rsp), %xmm4
	movdqu	192(%rax), %xmm12
	movdqu	224(%rax), %xmm13
	paddd	%xmm3, %xmm4
	movdqu	144(%rax), %xmm3
	paddd	%xmm2, %xmm3
	movdqu	144(%rsi), %xmm2
	paddd	%xmm2, %xmm3
	movdqu	160(%rdx), %xmm2
	movaps	%xmm2, -104(%rsp)
	movdqu	160(%rax), %xmm2
	paddd	-104(%rsp), %xmm2
	paddd	%xmm0, %xmm2
	movdqu	176(%rdx), %xmm0
	movaps	%xmm0, -104(%rsp)
	movdqu	176(%rax), %xmm0
	paddd	-104(%rsp), %xmm0
	paddd	%xmm14, %xmm0
	movdqu	208(%rax), %xmm14
	movaps	%xmm0, -104(%rsp)
	movdqu	192(%rdx), %xmm0
	paddd	%xmm0, %xmm12
	movdqu	192(%rsi), %xmm0
	paddd	%xmm0, %xmm12
	movdqu	208(%rdx), %xmm0
	movaps	%xmm12, -56(%rsp)
	paddd	%xmm0, %xmm14
	movdqu	208(%rsi), %xmm0
	paddd	%xmm0, %xmm14
	movdqu	224(%rdx), %xmm0
	movaps	%xmm14, -40(%rsp)
	paddd	%xmm0, %xmm13
	movdqu	224(%rsi), %xmm0
	paddd	%xmm0, %xmm13
	movaps	%xmm13, -24(%rsp)
	movdqu	240(%rdx), %xmm0
	movdqu	240(%rax), %xmm12
	movdqu	240(%rsi), %xmm14
	movdqu	(%rax), %xmm13
	paddd	%xmm0, %xmm12
	movdqu	(%rdx), %xmm0
	movq	1648(%rsp), %rdx
	paddd	%xmm12, %xmm14
	movaps	%xmm0, -8(%rsp)
	paddd	%xmm0, %xmm13
	movdqu	(%rsi), %xmm0
	movq	(%rdx,%r13,8), %rdx
	paddd	%xmm0, %xmm13
	movdqa	%xmm1, %xmm0
	movdqa	%xmm13, %xmm12
	pcmpgtd	%xmm1, %xmm12
	pand	%xmm12, %xmm0
	pandn	%xmm13, %xmm12
	por	%xmm0, %xmm12
	movdqa	%xmm11, %xmm0
	pcmpgtd	%xmm1, %xmm0
	movaps	%xmm12, 40(%rsp)
	movdqa	%xmm0, %xmm12
	movdqa	%xmm1, %xmm0
	pand	%xmm12, %xmm0
	pandn	%xmm11, %xmm12
	movdqa	%xmm10, %xmm11
	pcmpgtd	%xmm1, %xmm11
	por	%xmm0, %xmm12
	movdqa	%xmm1, %xmm0
	movaps	%xmm12, 56(%rsp)
	pand	%xmm11, %xmm0
	pandn	%xmm10, %xmm11
	movdqa	%xmm9, %xmm10
	pcmpgtd	%xmm1, %xmm10
	por	%xmm0, %xmm11
	movaps	%xmm11, 72(%rsp)
	movdqa	%xmm1, %xmm11
	pand	%xmm10, %xmm11
	pandn	%xmm9, %xmm10
	movdqa	%xmm8, %xmm9
	pcmpgtd	%xmm1, %xmm9
	por	%xmm11, %xmm10
	movaps	%xmm10, 88(%rsp)
	movdqa	%xmm1, %xmm10
	pand	%xmm9, %xmm10
	pandn	%xmm8, %xmm9
	movdqa	%xmm7, %xmm8
	pcmpgtd	%xmm1, %xmm8
	por	%xmm10, %xmm9
	movaps	%xmm9, 104(%rsp)
	movdqa	%xmm1, %xmm9
	pand	%xmm8, %xmm9
	pandn	%xmm7, %xmm8
	movdqa	%xmm6, %xmm7
	pcmpgtd	%xmm1, %xmm7
	por	%xmm9, %xmm8
	movaps	%xmm8, 120(%rsp)
	movdqa	%xmm1, %xmm8
	pand	%xmm7, %xmm8
	pandn	%xmm6, %xmm7
	movdqa	%xmm5, %xmm6
	pcmpgtd	%xmm1, %xmm6
	por	%xmm8, %xmm7
	movaps	%xmm7, 136(%rsp)
	movdqa	%xmm1, %xmm7
	pand	%xmm6, %xmm7
	pandn	%xmm5, %xmm6
	por	%xmm7, %xmm6
	movdqa	%xmm1, %xmm7
	movaps	%xmm6, 152(%rsp)
	movdqa	%xmm4, %xmm6
	pcmpgtd	%xmm1, %xmm6
	movdqa	%xmm6, %xmm5
	movdqa	%xmm1, %xmm6
	pand	%xmm5, %xmm6
	pandn	%xmm4, %xmm5
	movdqa	%xmm3, %xmm4
	pcmpgtd	%xmm1, %xmm4
	por	%xmm6, %xmm5
	movaps	%xmm5, 168(%rsp)
	movdqa	%xmm1, %xmm5
	pand	%xmm4, %xmm5
	pandn	%xmm3, %xmm4
	movdqa	%xmm2, %xmm3
	por	%xmm5, %xmm4
	pcmpgtd	%xmm1, %xmm3
	movdqa	-24(%rsp), %xmm5
	movaps	%xmm4, 184(%rsp)
	movdqa	-104(%rsp), %xmm4
	pand	%xmm3, %xmm7
	pandn	%xmm2, %xmm3
	movdqa	%xmm4, %xmm2
	pcmpgtd	%xmm1, %xmm2
	por	%xmm7, %xmm3
	movaps	%xmm3, 200(%rsp)
	movdqa	%xmm1, %xmm3
	pand	%xmm2, %xmm3
	pandn	%xmm4, %xmm2
	movdqa	-40(%rsp), %xmm4
	por	%xmm3, %xmm2
	movdqa	-56(%rsp), %xmm3
	movq	%rdx, -56(%rsp)
	movaps	%xmm2, 216(%rsp)
	movdqa	%xmm1, %xmm2
	movq	1664(%rsp), %rdx
	movdqa	%xmm3, %xmm0
	pcmpgtd	%xmm1, %xmm0
	andq	(%rdx,%r13,8), %rcx
	xorl	%r13d, %r13d
	pand	%xmm0, %xmm2
	pandn	%xmm3, %xmm0
	por	%xmm2, %xmm0
	movdqa	%xmm1, %xmm2
	movaps	%xmm0, 232(%rsp)
	movdqa	%xmm4, %xmm0
	pcmpgtd	%xmm1, %xmm0
	pand	%xmm0, %xmm2
	pandn	%xmm4, %xmm0
	por	%xmm2, %xmm0
	movdqa	%xmm1, %xmm2
	movaps	%xmm0, 248(%rsp)
	movdqa	%xmm5, %xmm0
	pcmpgtd	%xmm1, %xmm0
	pand	%xmm0, %xmm2
	pandn	%xmm5, %xmm0
	por	%xmm2, %xmm0
	movdqa	%xmm1, %xmm2
	movaps	%xmm0, 264(%rsp)
	movdqa	%xmm14, %xmm0
	pcmpgtd	%xmm1, %xmm0
	pand	%xmm0, %xmm2
	pandn	%xmm14, %xmm0
	por	%xmm2, %xmm0
	movaps	%xmm0, 280(%rsp)
	movq	%rcx, -104(%rsp)
	movdqu	(%r15), %xmm0
	xorl	%ecx, %ecx
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 296(%rsp)
	movdqu	16(%r15), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 312(%rsp)
	movdqu	32(%r15), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 328(%rsp)
	movdqu	48(%r15), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 344(%rsp)
	movdqu	64(%r15), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 360(%rsp)
	movdqu	80(%r15), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 376(%rsp)
	movdqu	96(%r15), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 392(%rsp)
	movdqu	112(%r15), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 408(%rsp)
	movdqu	128(%r15), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 424(%rsp)
	movdqu	144(%r15), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 440(%rsp)
	movdqu	160(%r15), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 456(%rsp)
	movdqu	176(%r15), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 472(%rsp)
	movdqu	192(%r15), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 488(%rsp)
	movdqu	208(%r15), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 504(%rsp)
	movdqu	224(%r15), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 520(%rsp)
	movdqu	240(%r15), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 536(%rsp)
	movdqu	(%r14), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 552(%rsp)
	movdqu	16(%r14), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 568(%rsp)
	movdqu	32(%r14), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 584(%rsp)
	movdqu	48(%r14), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 600(%rsp)
	movdqu	64(%r14), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 616(%rsp)
	movdqu	80(%r14), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 632(%rsp)
	movdqu	96(%r14), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 648(%rsp)
	movdqu	112(%r14), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 664(%rsp)
	movdqu	128(%r14), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 680(%rsp)
	movdqu	144(%r14), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 696(%rsp)
	movdqu	160(%r14), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 712(%rsp)
	movdqu	176(%r14), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 728(%rsp)
	movdqu	192(%r14), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 744(%rsp)
	movdqu	208(%r14), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 760(%rsp)
	movdqu	224(%r14), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 776(%rsp)
	movdqu	240(%r14), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 792(%rsp)
	.p2align 4,,10
	.p2align 3
.L4:
	movl	(%r12,%rcx,4), %edx
	cmpl	%edx, (%rdi,%rcx,4)
	setge	%dl
	movzbl	%dl, %edx
	salq	%cl, %rdx
	addq	$1, %rcx
	orq	%rdx, %r13
	cmpq	$64, %rcx
	jne	.L4
	movq	%rsi, -40(%rsp)
	movq	-56(%rsp), %rdx
	xorl	%ecx, %ecx
	andq	-88(%rsp), %rdx
	movq	%rdx, -56(%rsp)
	andq	%rdx, %r13
	xorl	%edx, %edx
	.p2align 4,,10
	.p2align 3
.L5:
	movl	0(%rbp,%rcx,4), %esi
	cmpl	%esi, (%rdi,%rcx,4)
	setge	%sil
	movzbl	%sil, %esi
	salq	%cl, %rsi
	addq	$1, %rcx
	orq	%rsi, %rdx
	cmpq	$64, %rcx
	jne	.L5
	movq	-40(%rsp), %rsi
	movq	-88(%rsp), %rcx
	movq	%rax, -40(%rsp)
	andq	-104(%rsp), %rcx
	movq	%rsi, -88(%rsp)
	andq	%rcx, %rdx
	xorl	%ecx, %ecx
	.p2align 4,,10
	.p2align 3
.L6:
	movq	%rdx, %rax
	movq	%r11, %rsi
	shrq	%cl, %rax
	andl	$1, %eax
	subq	%rax, %rsi
	movl	%esi, (%r9,%rcx,4)
	addq	$1, %rcx
	cmpq	$64, %rcx
	jne	.L6
	xorl	%ecx, %ecx
	.p2align 4,,10
	.p2align 3
.L7:
	movq	%rdx, %rax
	movq	%r10, %rsi
	shrq	%cl, %rax
	andl	$1, %eax
	subq	%rax, %rsi
	movl	%esi, (%r8,%rcx,4)
	addq	$1, %rcx
	cmpq	$64, %rcx
	jne	.L7
	movq	-104(%rsp), %rdx
	andq	-56(%rsp), %rdx
	movq	-88(%rsp), %rsi
	movq	-40(%rsp), %rax
	movq	%rdx, -88(%rsp)
	xorl	%edx, %edx
	jmp	.L10
	.p2align 4,,10
	.p2align 3
.L23:
	movl	(%r9,%rdx,4), %ecx
	movl	%ecx, (%rbx,%rdx,4)
	addq	$1, %rdx
	cmpq	$64, %rdx
	je	.L22
.L10:
	btq	%rdx, %r13
	jc	.L23
	movl	(%r8,%rdx,4), %ecx
	movl	%ecx, (%rbx,%rdx,4)
	addq	$1, %rdx
	cmpq	$64, %rdx
	jne	.L10
.L22:
	movq	-112(%rsp), %rcx
	movq	-88(%rsp), %r13
	addq	$256, %rax
	addq	$256, %rsi
	movq	1688(%rsp), %rdx
	addq	$256, %r15
	movdqa	1320(%rsp), %xmm7
	addq	$256, %r14
	movdqa	1336(%rsp), %xmm6
	movdqa	1400(%rsp), %xmm5
	movdqa	1496(%rsp), %xmm4
	movq	%r13, (%rdx,%rcx,8)
	addq	$1, %rcx
	movdqa	1528(%rsp), %xmm3
	movq	-72(%rsp), %rdx
	movups	%xmm7, (%rdx)
	addq	$256, %rdx
	movdqa	1352(%rsp), %xmm7
	movups	%xmm6, -240(%rdx)
	movdqa	1368(%rsp), %xmm6
	movups	%xmm7, -224(%rdx)
	movdqa	1384(%rsp), %xmm7
	movups	%xmm6, -208(%rdx)
	movdqa	1416(%rsp), %xmm6
	movups	%xmm7, -192(%rdx)
	movdqa	1432(%rsp), %xmm7
	movups	%xmm5, -176(%rdx)
	movdqa	1448(%rsp), %xmm5
	movups	%xmm6, -160(%rdx)
	movdqa	1464(%rsp), %xmm6
	movups	%xmm7, -144(%rdx)
	movdqa	1480(%rsp), %xmm7
	movups	%xmm5, -128(%rdx)
	movdqa	1512(%rsp), %xmm5
	movups	%xmm6, -112(%rdx)
	movups	%xmm7, -96(%rdx)
	movups	%xmm4, -80(%rdx)
	movups	%xmm5, -64(%rdx)
	movups	%xmm3, -48(%rdx)
	movdqa	1544(%rsp), %xmm6
	movdqa	1560(%rsp), %xmm7
	subq	$64, -80(%rsp)
	movups	%xmm6, -32(%rdx)
	movups	%xmm7, -16(%rdx)
	movq	%rdx, -72(%rsp)
	movq	8(%rsp), %rdx
	addq	$256, -64(%rsp)
	movq	%rcx, -112(%rsp)
	cmpq	%rdx, %rcx
	jne	.L11
.L1:
	addq	$1584, %rsp
	popq	%rbx
	popq	%rbp
	popq	%r12
	popq	%r13
	popq	%r14
	popq	%r15
	ret
	.size	derpish, .-derpish
	.section	.rodata.cst16,"aM",@progbits,16
	.align 16
.LC0:
	.long	10
	.long	10
	.long	10
	.long	10
	.align 16
.LC1:
	.long	1
	.long	1
	.long	1
	.long	1
	.ident	"GCC: (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0"
	.section	.note.GNU-stack,"",@progbits
	.section	.note.gnu.property,"a"
	.align 8
	.long	1f - 0f
	.long	4f - 1f
	.long	5
0:
	.string	"GNU"
1:
	.align 8
	.long	0xc0000002
	.long	3f - 2f
2:
	.long	0x3
3:
	.align 8
4:
