	.file	"k.c"
	.text
	.p2align 4
	.globl	derpish
	.type	derpish, @function
derpish:
	endbr64
	pushq	%rbp
	movq	%rsp, %rbp
	pushq	%r15
	pushq	%r14
	pushq	%r13
	pushq	%r12
	pushq	%rbx
	andq	$-64, %rsp
	subq	$1480, %rsp
	cmpq	$0, 48(%rbp)
	jle	.L20
	movl	$10, %eax
	leaq	712(%rsp), %rbx
	movq	$0, -64(%rsp)
	vmovq	%rdi, %xmm12
	vpbroadcastd	%eax, %zmm11
	movl	$1, %eax
	vmovq	%r8, %xmm13
	movl	$2, %edi
	vmovq	%r9, %xmm16
	vpbroadcastd	%eax, %zmm6
	leaq	-56(%rsp), %r9
	movq	%rbx, %rax
	leaq	968(%rsp), %r13
	vmovq	%rsi, %xmm14
	movq	%r9, %rbx
	xorl	%r8d, %r8d
	leaq	1224(%rsp), %r12
	movl	$3, %esi
	movq	%rax, %r9
	vmovq	%rcx, %xmm15
	vmovdqa	%xmm12, %xmm0
	movq	%rdx, %rcx
	movq	%r12, %r15
	leaq	200(%rsp), %r10
	leaq	456(%rsp), %r11
	vmovdqa	%xmm13, %xmm1
	movq	%r13, %rdx
	.p2align 4,,10
	.p2align 3
.L2:
	movq	48(%rbp), %rax
	movq	$-1, %r14
	subq	%r8, %rax
	cmpq	$63, %rax
	jg	.L3
	movl	48(%rbp), %eax
	movl	$1, %r14d
	subl	%r8d, %eax
	shlx	%rax, %r14, %rax
	leaq	-1(%rax), %r14
.L3:
	movq	-64(%rsp), %rax
	vmovq	%xmm15, %r13
	vmovq	%xmm14, %r12
	movq	(%r12,%rax,8), %r12
	andq	0(%r13,%rax,8), %r12
	vmovq	%xmm16, %r13
	andq	0(%r13,%rax,8), %r12
	vmovq	%xmm0, %r13
	vmovdqu32	64(%r13,%r8,4), %zmm2
	vmovq	%xmm1, %r13
	andq	%r14, %r12
	vpaddd	64(%rcx,%r8,4), %zmm2, %zmm9
	vpaddd	64(%r13,%r8,4), %zmm9, %zmm9
	vmovq	%xmm0, %r13
	vmovdqu32	128(%r13,%r8,4), %zmm3
	vmovq	%xmm1, %r13
	vpaddd	128(%rcx,%r8,4), %zmm3, %zmm8
	vpaddd	128(%r13,%r8,4), %zmm8, %zmm8
	vmovq	%xmm0, %r13
	vpminsd	%zmm11, %zmm9, %zmm9
	vmovdqu32	192(%r13,%r8,4), %zmm4
	vmovq	%xmm1, %r13
	vpaddd	192(%rcx,%r8,4), %zmm4, %zmm7
	vmovdqa32	%zmm9, 8(%rsp)
	vpaddd	192(%r13,%r8,4), %zmm7, %zmm7
	vmovq	%xmm0, %r13
	vpminsd	%zmm11, %zmm8, %zmm8
	vmovdqu32	0(%r13,%r8,4), %zmm5
	vmovq	%xmm1, %r13
	vpaddd	(%rcx,%r8,4), %zmm5, %zmm10
	vmovdqa32	%zmm8, 72(%rsp)
	vpaddd	0(%r13,%r8,4), %zmm10, %zmm10
	movq	24(%rbp), %r13
	vpminsd	%zmm11, %zmm7, %zmm7
	vmovdqa32	%zmm7, 136(%rsp)
	movq	0(%r13,%rax,8), %r13
	vpminsd	%zmm11, %zmm10, %zmm10
	vmovdqa32	%zmm10, -56(%rsp)
	movq	%r13, -80(%rsp)
	movq	40(%rbp), %r13
	andq	0(%r13,%rax,8), %r14
	movq	16(%rbp), %rax
	movq	%r14, -72(%rsp)
	xorl	%r14d, %r14d
	vpaddd	(%rax,%r8,4), %zmm6, %zmm7
	vmovdqa32	%zmm7, 200(%rsp)
	vpaddd	64(%rax,%r8,4), %zmm6, %zmm7
	vmovdqa32	%zmm7, 264(%rsp)
	vpaddd	128(%rax,%r8,4), %zmm6, %zmm7
	vmovdqa32	%zmm7, 328(%rsp)
	movq	-80(%rsp), %r13
	vpaddd	192(%rax,%r8,4), %zmm6, %zmm7
	movq	32(%rbp), %rax
	movq	%r12, -80(%rsp)
	movq	%r8, %r12
	vmovdqa32	%zmm7, 392(%rsp)
	vpaddd	(%rax,%r8,4), %zmm6, %zmm7
	vmovdqa32	%zmm7, 456(%rsp)
	vpaddd	64(%rax,%r8,4), %zmm6, %zmm7
	vmovdqa32	%zmm7, 520(%rsp)
	vpaddd	128(%rax,%r8,4), %zmm6, %zmm7
	vmovdqa32	%zmm7, 584(%rsp)
	vpaddd	192(%rax,%r8,4), %zmm6, %zmm7
	xorl	%eax, %eax
	vmovdqa32	%zmm7, 648(%rsp)
	.p2align 4,,10
	.p2align 3
.L4:
	movl	(%r10,%rax,4), %r8d
	cmpl	%r8d, (%rbx,%rax,4)
	setge	%r8b
	movzbl	%r8b, %r8d
	shlx	%rax, %r8, %r8
	addq	$1, %rax
	orq	%r8, %r14
	cmpq	$64, %rax
	jne	.L4
	movq	%r12, %r8
	movq	-80(%rsp), %r12
	xorl	%eax, %eax
	andq	%r12, %r13
	andq	%r13, %r14
	movq	%r13, -80(%rsp)
	xorl	%r13d, %r13d
	movq	%r14, -88(%rsp)
	movq	%r12, %r14
	movq	%r8, %r12
	.p2align 4,,10
	.p2align 3
.L5:
	movl	(%r11,%rax,4), %r8d
	cmpl	%r8d, (%rbx,%rax,4)
	setge	%r8b
	movzbl	%r8b, %r8d
	shlx	%rax, %r8, %r8
	addq	$1, %rax
	orq	%r8, %r13
	cmpq	$64, %rax
	jne	.L5
	movq	%r12, %r8
	movq	%r14, %r12
	andq	-72(%rsp), %r12
	xorl	%eax, %eax
	andq	%r13, %r12
	movq	%r8, %r14
	.p2align 4,,10
	.p2align 3
.L6:
	shrx	%rax, %r12, %r13
	movq	%rdi, %r8
	andl	$1, %r13d
	subq	%r13, %r8
	movl	%r8d, (%rdx,%rax,4)
	addq	$1, %rax
	cmpq	$64, %rax
	jne	.L6
	xorl	%eax, %eax
	movq	%r12, %r8
	.p2align 4,,10
	.p2align 3
.L7:
	shrx	%rax, %r8, %r13
	movq	%rsi, %r12
	andl	$1, %r13d
	subq	%r13, %r12
	movl	%r12d, (%r15,%rax,4)
	addq	$1, %rax
	cmpq	$64, %rax
	jne	.L7
	movq	-72(%rsp), %r12
	movq	%r14, %r8
	andq	-80(%rsp), %r12
	xorl	%eax, %eax
	movq	-88(%rsp), %r14
	jmp	.L10
	.p2align 4,,10
	.p2align 3
.L24:
	movl	(%rdx,%rax,4), %r13d
	movl	%r13d, (%r9,%rax,4)
	addq	$1, %rax
	cmpq	$64, %rax
	je	.L23
.L10:
	btq	%rax, %r14
	jc	.L24
	movl	(%r15,%rax,4), %r13d
	movl	%r13d, (%r9,%rax,4)
	addq	$1, %rax
	cmpq	$64, %rax
	jne	.L10
.L23:
	movq	-64(%rsp), %rax
	movq	64(%rbp), %r14
	vmovdqa32	712(%rsp), %zmm2
	vmovdqa32	776(%rsp), %zmm3
	vmovdqa32	840(%rsp), %zmm4
	movq	%r12, (%r14,%rax,8)
	addq	$1, %rax
	movq	72(%rbp), %r14
	movq	%rax, -64(%rsp)
	vmovdqa32	904(%rsp), %zmm5
	vmovdqu32	%zmm2, (%r14,%r8,4)
	vmovdqu32	%zmm3, 64(%r14,%r8,4)
	vmovdqu32	%zmm4, 128(%r14,%r8,4)
	vmovdqu32	%zmm5, 192(%r14,%r8,4)
	addq	$64, %r8
	cmpq	48(%rbp), %r8
	jl	.L2
	vzeroupper
.L20:
	leaq	-40(%rbp), %rsp
	popq	%rbx
	popq	%r12
	popq	%r13
	popq	%r14
	popq	%r15
	popq	%rbp
	ret
	.size	derpish, .-derpish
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
