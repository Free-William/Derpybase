	.file	"k.c"
	.text
	.p2align 4
	.globl	derpish
	.type	derpish, @function
derpish:
	endbr64
	pushq	%rbp
	movq	%rdx, %r10
	movq	%rsp, %rbp
	pushq	%r15
	pushq	%r14
	pushq	%r13
	pushq	%r12
	pushq	%rbx
	andq	$-64, %rsp
	subq	$1800, %rsp
	movq	48(%rbp), %rdx
	testq	%rdx, %rdx
	jle	.L36
	leaq	-1(%rdx), %rax
	movq	72(%rbp), %rbx
	movq	%rdx, -16(%rsp)
	movq	%r8, %r11
	shrq	$6, %rax
	movq	$0, (%rsp)
	leaq	1544(%rsp), %r14
	leaq	264(%rsp), %r13
	addq	$1, %rax
	movq	%rdi, -8(%rsp)
	movq	32(%rbp), %r12
	movq	%r14, %r8
	movq	%rax, -40(%rsp)
	leaq	8(%rsp), %rax
	movq	%r13, %r14
	leaq	1288(%rsp), %r15
	vmovq	%rax, %xmm0
	leaq	520(%rsp), %rax
	movq	%rbx, -24(%rsp)
	movq	16(%rbp), %rbx
	vmovq	%rax, %xmm6
	leaq	776(%rsp), %rax
	vmovq	%rsi, %xmm13
	movq	%r15, %rsi
	vmovq	%rax, %xmm5
	leaq	1032(%rsp), %rax
	vmovq	%rcx, %xmm14
	vmovq	%rax, %xmm1
	movl	$10, %eax
	vmovq	%r9, %xmm15
	vpbroadcastd	%eax, %zmm12
	movl	$1, %eax
	vpbroadcastd	%eax, %zmm11
	.p2align 4,,10
	.p2align 3
.L23:
	movq	-16(%rsp), %rax
	movl	$1, %ecx
	movl	%eax, %edx
	shlx	%rdx, %rcx, %r9
	subq	$1, %r9
	cmpq	$64, %rax
	movq	$-1, %rax
	cmovge	%rax, %r9
	movq	(%rsp), %rax
	vmovq	%xmm13, %rcx
	xorl	%edi, %edi
	movq	(%rcx,%rax,8), %r13
	vmovq	%xmm14, %rcx
	movq	(%rcx,%rax,8), %r15
	vmovq	%xmm15, %rcx
	movq	(%rcx,%rax,8), %rax
	movq	-8(%rsp), %rcx
	movq	%rax, -32(%rsp)
	xorl	%eax, %eax
	.p2align 4,,10
	.p2align 3
.L6:
	movl	(%r10,%rax,4), %edx
	addl	(%rcx,%rax,4), %edx
	setno	%dl
	movzbl	%dl, %edx
	shlx	%rax, %rdx, %rdx
	addq	$1, %rax
	orq	%rdx, %rdi
	cmpq	$64, %rax
	jne	.L6
	movq	-8(%rsp), %rax
	xorl	%edx, %edx
	vmovdqu32	(%rax), %zmm2
	vpaddd	(%r10), %zmm2, %zmm10
	vmovdqu32	64(%rax), %zmm3
	vmovdqu32	192(%rax), %zmm2
	vpaddd	64(%r10), %zmm3, %zmm9
	vmovdqa32	%zmm10, 8(%rsp)
	vmovdqu32	128(%rax), %zmm4
	xorl	%eax, %eax
	vpaddd	128(%r10), %zmm4, %zmm8
	vmovdqa32	%zmm2, -120(%rsp)
	vpaddd	192(%r10), %zmm2, %zmm7
	movq	%r10, -120(%rsp)
	movq	%rdi, %r10
	movq	%rdx, %rdi
	vmovq	%xmm0, %rdx
	vmovdqa32	%zmm9, 72(%rsp)
	vmovdqa32	%zmm8, 136(%rsp)
	vmovdqa32	%zmm7, 200(%rsp)
	.p2align 4,,10
	.p2align 3
.L9:
	movl	(%r11,%rax,4), %ecx
	addl	(%rdx,%rax,4), %ecx
	setno	%cl
	movzbl	%cl, %ecx
	shlx	%rax, %rcx, %rcx
	addq	$1, %rax
	orq	%rcx, %rdi
	cmpq	$64, %rax
	jne	.L9
	andq	%r15, %r13
	andq	-32(%rsp), %r13
	vmovq	%rdx, %xmm0
	movq	%rdi, %rdx
	movq	%r13, %rax
	movq	%r10, %rdi
	movq	24(%rbp), %rcx
	vpaddd	(%r11), %zmm10, %zmm10
	andq	%r9, %rax
	movq	-120(%rsp), %r10
	xorl	%r13d, %r13d
	vpaddd	64(%r11), %zmm9, %zmm9
	andq	%rdi, %rax
	vpminsd	%zmm12, %zmm10, %zmm10
	vpaddd	128(%r11), %zmm8, %zmm8
	movq	%rax, -32(%rsp)
	movq	(%rsp), %rax
	vpminsd	%zmm12, %zmm9, %zmm9
	vpaddd	192(%r11), %zmm7, %zmm7
	vpminsd	%zmm12, %zmm8, %zmm8
	vmovdqa32	%zmm10, 264(%rsp)
	vmovdqa32	%zmm9, 328(%rsp)
	movq	(%rcx,%rax,8), %r15
	movq	40(%rbp), %rcx
	vpminsd	%zmm12, %zmm7, %zmm7
	vmovdqa32	%zmm8, 392(%rsp)
	vmovdqa32	%zmm7, 456(%rsp)
	movq	(%rcx,%rax,8), %rcx
	xorl	%eax, %eax
	.p2align 4,,10
	.p2align 3
.L12:
	movl	(%rbx,%rax,4), %edi
	addl	$1, %edi
	setno	%dil
	movzbl	%dil, %edi
	shlx	%rax, %rdi, %rdi
	addq	$1, %rax
	orq	%rdi, %r13
	cmpq	$64, %rax
	jne	.L12
	vpaddd	(%rbx), %zmm11, %zmm7
	andq	%r9, %r15
	xorl	%eax, %eax
	movq	%r15, -120(%rsp)
	xorl	%r15d, %r15d
	vmovdqa32	%zmm7, 520(%rsp)
	vpaddd	64(%rbx), %zmm11, %zmm7
	vmovdqa32	%zmm7, 584(%rsp)
	vpaddd	128(%rbx), %zmm11, %zmm7
	vmovdqa32	%zmm7, 648(%rsp)
	vpaddd	192(%rbx), %zmm11, %zmm7
	vmovdqa32	%zmm7, 712(%rsp)
	.p2align 4,,10
	.p2align 3
.L15:
	movl	(%r12,%rax,4), %edi
	addl	$1, %edi
	setno	%dil
	movzbl	%dil, %edi
	shlx	%rax, %rdi, %rdi
	addq	$1, %rax
	orq	%rdi, %r15
	cmpq	$64, %rax
	jne	.L15
	vpaddd	(%r12), %zmm11, %zmm7
	movq	%rcx, %rax
	andq	%r9, %rax
	xorl	%r9d, %r9d
	vmovdqa32	%zmm7, 776(%rsp)
	andq	%r15, %rax
	vpaddd	64(%r12), %zmm11, %zmm7
	vmovq	%xmm6, %r15
	movq	%rax, %rcx
	xorl	%eax, %eax
	vmovdqa32	%zmm7, 840(%rsp)
	vpaddd	128(%r12), %zmm11, %zmm7
	vmovdqa32	%zmm7, 904(%rsp)
	vpaddd	192(%r12), %zmm11, %zmm7
	vmovdqa32	%zmm7, 968(%rsp)
	.p2align 4,,10
	.p2align 3
.L16:
	movl	(%r15,%rax,4), %edi
	cmpl	%edi, (%r14,%rax,4)
	setge	%dil
	movzbl	%dil, %edi
	shlx	%rax, %rdi, %rdi
	addq	$1, %rax
	orq	%rdi, %r9
	cmpq	$64, %rax
	jne	.L16
	movq	-120(%rsp), %rdi
	andq	-32(%rsp), %rdx
	vmovq	%r15, %xmm6
	xorl	%eax, %eax
	movq	%r10, -32(%rsp)
	xorl	%r15d, %r15d
	movq	%rdx, %r10
	andq	%rdx, %rdi
	vmovq	%xmm5, %rdx
	andq	%r13, %rdi
	andq	%rdi, %r9
	.p2align 4,,10
	.p2align 3
.L17:
	movl	(%rdx,%rax,4), %r13d
	cmpl	%r13d, (%r14,%rax,4)
	setge	%r13b
	movzbl	%r13b, %r13d
	shlx	%rax, %r13, %r13
	addq	$1, %rax
	orq	%r13, %r15
	cmpq	$64, %rax
	jne	.L17
	vmovq	%rdx, %xmm5
	movq	%r10, %rdx
	movq	-32(%rsp), %r10
	xorl	%eax, %eax
	andq	%rcx, %rdx
	andq	%r15, %rdx
	movq	%rdx, %r13
	.p2align 4,,10
	.p2align 3
.L18:
	shrx	%rax, %r13, %rdx
	movl	$2, %r15d
	andl	$1, %edx
	subq	%rdx, %r15
	movl	%r15d, (%rsi,%rax,4)
	addq	$1, %rax
	cmpq	$64, %rax
	jne	.L18
	xorl	%eax, %eax
	.p2align 4,,10
	.p2align 3
.L19:
	shrx	%rax, %r13, %rdx
	movl	$3, %r15d
	andl	$1, %edx
	subq	%rdx, %r15
	movl	%r15d, (%r8,%rax,4)
	addq	$1, %rax
	cmpq	$64, %rax
	jne	.L19
	andq	%rdi, %rcx
	xorl	%eax, %eax
	vmovq	%xmm1, %rdi
	jmp	.L22
	.p2align 4,,10
	.p2align 3
.L40:
	movl	(%rsi,%rax,4), %edx
	movl	%edx, (%rdi,%rax,4)
	addq	$1, %rax
	cmpq	$64, %rax
	je	.L39
.L22:
	btq	%rax, %r9
	jc	.L40
	movl	(%r8,%rax,4), %edx
	movl	%edx, (%rdi,%rax,4)
	addq	$1, %rax
	cmpq	$64, %rax
	jne	.L22
.L39:
	movq	(%rsp), %rdx
	movq	64(%rbp), %rax
	vmovq	%rdi, %xmm1
	addq	$256, %r12
	subq	$64, -16(%rsp)
	addq	$256, %rbx
	vmovdqa32	1032(%rsp), %zmm4
	addq	$256, %r11
	movq	%rcx, (%rax,%rdx,8)
	movq	-24(%rsp), %rax
	movq	%rdx, %rcx
	addq	$256, %r10
	vmovdqa32	1096(%rsp), %zmm2
	addq	$1, %rcx
	vmovdqa32	1160(%rsp), %zmm3
	vmovdqu32	%zmm4, (%rax)
	addq	$256, %rax
	vmovdqa32	1224(%rsp), %zmm4
	vmovdqu32	%zmm2, -192(%rax)
	vmovdqu32	%zmm3, -128(%rax)
	vmovdqu32	%zmm4, -64(%rax)
	movq	%rax, -24(%rsp)
	movq	-40(%rsp), %rax
	addq	$256, -8(%rsp)
	movq	%rcx, (%rsp)
	cmpq	%rax, %rcx
	jne	.L23
	vzeroupper
.L36:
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
