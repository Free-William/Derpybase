	.file	"k.c"
	.text
	.p2align 4
	.globl	derpish
	.type	derpish, @function
derpish:
	endbr64
	pushq	%r15
	movq	%rdx, %r11
	pushq	%r14
	pushq	%r13
	pushq	%r12
	pushq	%rbp
	pushq	%rbx
	subq	$1856, %rsp
	movq	1944(%rsp), %rdx
	movq	%rsi, 24(%rsp)
	movq	%rcx, 32(%rsp)
	movq	%r9, 40(%rsp)
	testq	%rdx, %rdx
	jle	.L1
	movq	%rdi, %rax
	movq	%rdx, -80(%rsp)
	movq	%rdx, %rdi
	movq	1968(%rsp), %rdx
	movq	$0, -112(%rsp)
	movq	1928(%rsp), %r12
	movq	%r8, %rbx
	leaq	312(%rsp), %r10
	movq	%rdx, -72(%rsp)
	movq	%rax, %rdx
	leaq	-1(%rdi), %rax
	movq	1912(%rsp), %rbp
	shrq	$6, %rax
	movdqa	.LC0(%rip), %xmm1
	movdqa	.LC1(%rip), %xmm15
	leaq	568(%rsp), %r9
	addq	$1, %rax
	leaq	824(%rsp), %rdi
	leaq	1336(%rsp), %r14
	movq	%rax, 16(%rsp)
	leaq	56(%rsp), %rax
	leaq	1592(%rsp), %r13
	movq	%rax, 48(%rsp)
	leaq	1080(%rsp), %rax
	movq	%rax, -64(%rsp)
	.p2align 4,,10
	.p2align 3
.L23:
	movq	-80(%rsp), %rax
	movl	$1, %esi
	movl	%eax, %ecx
	salq	%cl, %rsi
	movq	%rsi, %rcx
	movq	$-1, %rsi
	subq	$1, %rcx
	cmpq	$64, %rax
	movq	-112(%rsp), %rax
	cmovl	%rcx, %rsi
	xorl	%ecx, %ecx
	xorl	%r8d, %r8d
	movq	%rsi, -88(%rsp)
	movq	24(%rsp), %rsi
	movq	(%rsi,%rax,8), %r15
	movq	32(%rsp), %rsi
	movq	(%rsi,%rax,8), %rsi
	movq	%rsi, 8(%rsp)
	movq	40(%rsp), %rsi
	movq	(%rsi,%rax,8), %rax
	movq	%rax, -56(%rsp)
	.p2align 4,,10
	.p2align 3
.L6:
	movl	(%r11,%rcx,4), %eax
	addl	(%rdx,%rcx,4), %eax
	setno	%al
	movzbl	%al, %eax
	salq	%cl, %rax
	addq	$1, %rcx
	orq	%rax, %r8
	cmpq	$64, %rcx
	jne	.L6
	movdqu	16(%r11), %xmm6
	movdqu	16(%rdx), %xmm12
	xorl	%ecx, %ecx
	xorl	%esi, %esi
	movdqu	(%r11), %xmm4
	movdqu	(%rdx), %xmm13
	movdqu	48(%rdx), %xmm2
	paddd	%xmm6, %xmm12
	movdqu	48(%r11), %xmm6
	movdqu	32(%rdx), %xmm14
	paddd	%xmm4, %xmm13
	movdqu	32(%r11), %xmm4
	movaps	%xmm12, 72(%rsp)
	paddd	%xmm6, %xmm2
	movdqu	64(%rdx), %xmm11
	movdqu	80(%rdx), %xmm10
	movaps	%xmm13, 56(%rsp)
	paddd	%xmm4, %xmm14
	movaps	%xmm2, -40(%rsp)
	movdqu	80(%r11), %xmm4
	movdqu	96(%r11), %xmm6
	movaps	%xmm2, 104(%rsp)
	movdqu	64(%r11), %xmm2
	movdqu	96(%rdx), %xmm9
	movdqu	112(%rdx), %xmm8
	paddd	%xmm4, %xmm10
	movdqu	128(%rdx), %xmm7
	movaps	%xmm14, 88(%rsp)
	movdqu	128(%r11), %xmm4
	paddd	%xmm2, %xmm11
	movdqu	112(%r11), %xmm2
	paddd	%xmm6, %xmm9
	movdqu	144(%rdx), %xmm3
	movaps	%xmm11, 120(%rsp)
	movdqu	144(%r11), %xmm5
	paddd	%xmm2, %xmm8
	paddd	%xmm4, %xmm7
	movaps	%xmm10, 136(%rsp)
	paddd	%xmm5, %xmm3
	movaps	%xmm7, 184(%rsp)
	movaps	%xmm3, -24(%rsp)
	movaps	%xmm3, 200(%rsp)
	movaps	%xmm9, 152(%rsp)
	movaps	%xmm8, 168(%rsp)
	movdqu	160(%rdx), %xmm5
	movdqu	160(%r11), %xmm6
	movdqu	176(%r11), %xmm2
	movdqu	192(%rdx), %xmm3
	movq	%r15, -8(%rsp)
	movdqu	192(%r11), %xmm4
	paddd	%xmm6, %xmm5
	movq	48(%rsp), %r15
	movdqu	176(%rdx), %xmm6
	movdqu	224(%rdx), %xmm0
	movaps	%xmm5, 216(%rsp)
	paddd	%xmm4, %xmm3
	movdqu	208(%rdx), %xmm4
	paddd	%xmm2, %xmm6
	movaps	%xmm3, 248(%rsp)
	movdqu	208(%r11), %xmm2
	movaps	%xmm6, 232(%rsp)
	paddd	%xmm2, %xmm4
	movdqu	224(%r11), %xmm2
	movaps	%xmm4, 264(%rsp)
	paddd	%xmm2, %xmm0
	movdqu	240(%r11), %xmm2
	movaps	%xmm0, -104(%rsp)
	movaps	%xmm0, 280(%rsp)
	movdqu	240(%rdx), %xmm0
	paddd	%xmm0, %xmm2
	movdqa	-104(%rsp), %xmm0
	movaps	%xmm2, 296(%rsp)
	.p2align 4,,10
	.p2align 3
.L9:
	movl	(%rbx,%rcx,4), %eax
	addl	(%r15,%rcx,4), %eax
	setno	%al
	movzbl	%al, %eax
	salq	%cl, %rax
	addq	$1, %rcx
	orq	%rax, %rsi
	cmpq	$64, %rcx
	jne	.L9
	movaps	%xmm0, -104(%rsp)
	movdqu	16(%rbx), %xmm0
	movq	-8(%rsp), %r15
	andq	8(%rsp), %r15
	andq	-56(%rsp), %r15
	paddd	%xmm0, %xmm12
	movdqu	32(%rbx), %xmm0
	andq	-88(%rsp), %r15
	movaps	%xmm12, -56(%rsp)
	movdqu	48(%rbx), %xmm12
	andq	%r8, %r15
	paddd	-40(%rsp), %xmm12
	paddd	%xmm0, %xmm14
	movdqu	64(%rbx), %xmm0
	movq	%r15, 8(%rsp)
	xorl	%r15d, %r15d
	movaps	%xmm12, -40(%rsp)
	movdqu	144(%rbx), %xmm12
	paddd	-24(%rsp), %xmm12
	paddd	%xmm0, %xmm11
	movdqu	80(%rbx), %xmm0
	movaps	%xmm12, -24(%rsp)
	movdqa	%xmm1, %xmm12
	paddd	%xmm0, %xmm10
	movdqu	96(%rbx), %xmm0
	paddd	%xmm0, %xmm9
	movdqu	112(%rbx), %xmm0
	paddd	%xmm0, %xmm8
	movdqu	128(%rbx), %xmm0
	paddd	%xmm0, %xmm7
	movdqu	160(%rbx), %xmm0
	paddd	%xmm0, %xmm5
	movdqu	176(%rbx), %xmm0
	movaps	%xmm5, -8(%rsp)
	movdqu	192(%rbx), %xmm5
	paddd	%xmm0, %xmm6
	movdqu	240(%rbx), %xmm0
	paddd	%xmm3, %xmm5
	movdqu	208(%rbx), %xmm3
	paddd	%xmm0, %xmm2
	movdqu	(%rbx), %xmm0
	paddd	%xmm3, %xmm4
	movdqu	224(%rbx), %xmm3
	paddd	-104(%rsp), %xmm3
	paddd	%xmm0, %xmm13
	movdqa	%xmm13, %xmm0
	pcmpgtd	%xmm1, %xmm0
	pand	%xmm0, %xmm12
	pandn	%xmm13, %xmm0
	movdqa	%xmm1, %xmm13
	por	%xmm12, %xmm0
	movdqa	-56(%rsp), %xmm12
	movaps	%xmm0, 312(%rsp)
	movdqa	%xmm12, %xmm0
	pcmpgtd	%xmm1, %xmm0
	pand	%xmm0, %xmm13
	pandn	%xmm12, %xmm0
	por	%xmm13, %xmm0
	movdqa	%xmm1, %xmm13
	movaps	%xmm0, 328(%rsp)
	movdqa	%xmm14, %xmm0
	pcmpgtd	%xmm1, %xmm0
	pand	%xmm0, %xmm13
	pandn	%xmm14, %xmm0
	por	%xmm13, %xmm0
	movdqa	%xmm1, %xmm13
	movaps	%xmm0, 344(%rsp)
	movdqa	-40(%rsp), %xmm14
	movq	1920(%rsp), %rcx
	movq	-112(%rsp), %rax
	movdqa	%xmm14, %xmm0
	pcmpgtd	%xmm1, %xmm0
	movq	(%rcx,%rax,8), %r8
	movq	1936(%rsp), %rcx
	movq	(%rcx,%rax,8), %rax
	xorl	%ecx, %ecx
	pand	%xmm0, %xmm13
	pandn	%xmm14, %xmm0
	movdqa	%xmm1, %xmm14
	por	%xmm13, %xmm0
	movq	%rax, -104(%rsp)
	movaps	%xmm0, 360(%rsp)
	movdqa	%xmm11, %xmm0
	pcmpgtd	%xmm1, %xmm0
	pand	%xmm0, %xmm14
	pandn	%xmm11, %xmm0
	movdqa	%xmm1, %xmm11
	por	%xmm14, %xmm0
	movaps	%xmm0, 376(%rsp)
	movdqa	%xmm10, %xmm0
	pcmpgtd	%xmm1, %xmm0
	pand	%xmm0, %xmm11
	pandn	%xmm10, %xmm0
	movdqa	%xmm1, %xmm10
	por	%xmm11, %xmm0
	movaps	%xmm0, 392(%rsp)
	movdqa	%xmm9, %xmm0
	pcmpgtd	%xmm1, %xmm0
	pand	%xmm0, %xmm10
	pandn	%xmm9, %xmm0
	movdqa	%xmm1, %xmm9
	por	%xmm10, %xmm0
	movaps	%xmm0, 408(%rsp)
	movdqa	%xmm8, %xmm0
	pcmpgtd	%xmm1, %xmm0
	pand	%xmm0, %xmm9
	pandn	%xmm8, %xmm0
	movdqa	%xmm1, %xmm8
	por	%xmm9, %xmm0
	movaps	%xmm0, 424(%rsp)
	movdqa	%xmm7, %xmm0
	pcmpgtd	%xmm1, %xmm0
	pand	%xmm0, %xmm8
	pandn	%xmm7, %xmm0
	movdqa	-24(%rsp), %xmm7
	por	%xmm8, %xmm0
	movdqa	%xmm1, %xmm8
	movaps	%xmm0, 440(%rsp)
	movdqa	%xmm7, %xmm0
	pcmpgtd	%xmm1, %xmm0
	pand	%xmm0, %xmm8
	pandn	%xmm7, %xmm0
	movdqa	-8(%rsp), %xmm7
	por	%xmm8, %xmm0
	movdqa	%xmm1, %xmm8
	movaps	%xmm0, 456(%rsp)
	movdqa	%xmm7, %xmm0
	pcmpgtd	%xmm1, %xmm0
	pand	%xmm0, %xmm8
	pandn	%xmm7, %xmm0
	movdqa	%xmm1, %xmm7
	por	%xmm8, %xmm0
	movaps	%xmm0, 472(%rsp)
	movdqa	%xmm6, %xmm0
	pcmpgtd	%xmm1, %xmm0
	pand	%xmm0, %xmm7
	pandn	%xmm6, %xmm0
	movdqa	%xmm1, %xmm6
	por	%xmm7, %xmm0
	movaps	%xmm0, 488(%rsp)
	movdqa	%xmm5, %xmm0
	pcmpgtd	%xmm1, %xmm0
	pand	%xmm0, %xmm6
	pandn	%xmm5, %xmm0
	movdqa	%xmm1, %xmm5
	por	%xmm6, %xmm0
	movaps	%xmm0, 504(%rsp)
	movdqa	%xmm4, %xmm0
	pcmpgtd	%xmm1, %xmm0
	pand	%xmm0, %xmm5
	pandn	%xmm4, %xmm0
	movdqa	%xmm1, %xmm4
	por	%xmm5, %xmm0
	movaps	%xmm0, 520(%rsp)
	movdqa	%xmm3, %xmm0
	pcmpgtd	%xmm1, %xmm0
	pand	%xmm0, %xmm4
	pandn	%xmm3, %xmm0
	movdqa	%xmm1, %xmm3
	por	%xmm4, %xmm0
	movaps	%xmm0, 536(%rsp)
	movdqa	%xmm2, %xmm0
	pcmpgtd	%xmm1, %xmm0
	pand	%xmm0, %xmm3
	pandn	%xmm2, %xmm0
	por	%xmm3, %xmm0
	movaps	%xmm0, 552(%rsp)
	.p2align 4,,10
	.p2align 3
.L12:
	movl	0(%rbp,%rcx,4), %eax
	addl	$1, %eax
	setno	%al
	movzbl	%al, %eax
	salq	%cl, %rax
	addq	$1, %rcx
	orq	%rax, %r15
	cmpq	$64, %rcx
	jne	.L12
	movdqu	0(%rbp), %xmm0
	andq	-88(%rsp), %r8
	xorl	%ecx, %ecx
	movq	%r8, -56(%rsp)
	xorl	%r8d, %r8d
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 568(%rsp)
	movdqu	16(%rbp), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 584(%rsp)
	movdqu	32(%rbp), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 600(%rsp)
	movdqu	48(%rbp), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 616(%rsp)
	movdqu	64(%rbp), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 632(%rsp)
	movdqu	80(%rbp), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 648(%rsp)
	movdqu	96(%rbp), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 664(%rsp)
	movdqu	112(%rbp), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 680(%rsp)
	movdqu	128(%rbp), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 696(%rsp)
	movdqu	144(%rbp), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 712(%rsp)
	movdqu	160(%rbp), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 728(%rsp)
	movdqu	176(%rbp), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 744(%rsp)
	movdqu	192(%rbp), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 760(%rsp)
	movdqu	208(%rbp), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 776(%rsp)
	movdqu	224(%rbp), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 792(%rsp)
	movdqu	240(%rbp), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 808(%rsp)
	.p2align 4,,10
	.p2align 3
.L15:
	movl	(%r12,%rcx,4), %eax
	addl	$1, %eax
	setno	%al
	movzbl	%al, %eax
	salq	%cl, %rax
	addq	$1, %rcx
	orq	%rax, %r8
	cmpq	$64, %rcx
	jne	.L15
	movdqu	(%r12), %xmm0
	movq	-104(%rsp), %rcx
	andq	-88(%rsp), %rcx
	paddd	%xmm15, %xmm0
	andq	%r8, %rcx
	xorl	%r8d, %r8d
	movaps	%xmm0, 824(%rsp)
	movdqu	16(%r12), %xmm0
	movq	%rcx, -88(%rsp)
	xorl	%ecx, %ecx
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 840(%rsp)
	movdqu	32(%r12), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 856(%rsp)
	movdqu	48(%r12), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 872(%rsp)
	movdqu	64(%r12), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 888(%rsp)
	movdqu	80(%r12), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 904(%rsp)
	movdqu	96(%r12), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 920(%rsp)
	movdqu	112(%r12), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 936(%rsp)
	movdqu	128(%r12), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 952(%rsp)
	movdqu	144(%r12), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 968(%rsp)
	movdqu	160(%r12), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 984(%rsp)
	movdqu	176(%r12), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 1000(%rsp)
	movdqu	192(%r12), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 1016(%rsp)
	movdqu	208(%r12), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 1032(%rsp)
	movdqu	224(%r12), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 1048(%rsp)
	movdqu	240(%r12), %xmm0
	paddd	%xmm15, %xmm0
	movaps	%xmm0, 1064(%rsp)
	.p2align 4,,10
	.p2align 3
.L16:
	movl	(%r9,%rcx,4), %eax
	cmpl	%eax, (%r10,%rcx,4)
	setge	%al
	movzbl	%al, %eax
	salq	%cl, %rax
	addq	$1, %rcx
	orq	%rax, %r8
	cmpq	$64, %rcx
	jne	.L16
	movq	-56(%rsp), %rax
	andq	8(%rsp), %rsi
	xorl	%ecx, %ecx
	andq	%rsi, %rax
	andq	%r15, %rax
	xorl	%r15d, %r15d
	andq	%rax, %r8
	movq	%r8, -104(%rsp)
	.p2align 4,,10
	.p2align 3
.L17:
	movl	(%rdi,%rcx,4), %r8d
	cmpl	%r8d, (%r10,%rcx,4)
	setge	%r8b
	movzbl	%r8b, %r8d
	salq	%cl, %r8
	addq	$1, %rcx
	orq	%r8, %r15
	cmpq	$64, %rcx
	jne	.L17
	movq	%r12, 8(%rsp)
	andq	-88(%rsp), %rsi
	xorl	%ecx, %ecx
	movq	-64(%rsp), %r12
	andq	%r15, %rsi
	.p2align 4,,10
	.p2align 3
.L18:
	movq	%rsi, %r8
	movl	$2, %r15d
	shrq	%cl, %r8
	andl	$1, %r8d
	subq	%r8, %r15
	movl	%r15d, (%r12,%rcx,4)
	addq	$1, %rcx
	cmpq	$64, %rcx
	jne	.L18
	movq	8(%rsp), %r12
	xorl	%ecx, %ecx
	.p2align 4,,10
	.p2align 3
.L19:
	movq	%rsi, %r8
	movl	$3, %r15d
	shrq	%cl, %r8
	andl	$1, %r8d
	subq	%r8, %r15
	movl	%r15d, (%r14,%rcx,4)
	addq	$1, %rcx
	cmpq	$64, %rcx
	jne	.L19
	movq	-104(%rsp), %r8
	movq	-64(%rsp), %r15
	xorl	%ecx, %ecx
	andq	-88(%rsp), %rax
	jmp	.L22
	.p2align 4,,10
	.p2align 3
.L39:
	movl	(%r15,%rcx,4), %esi
	movl	%esi, 0(%r13,%rcx,4)
	addq	$1, %rcx
	cmpq	$64, %rcx
	je	.L38
.L22:
	btq	%rcx, %r8
	jc	.L39
	movl	(%r14,%rcx,4), %esi
	movl	%esi, 0(%r13,%rcx,4)
	addq	$1, %rcx
	cmpq	$64, %rcx
	jne	.L22
.L38:
	movq	-112(%rsp), %rsi
	addq	$256, %r12
	movq	1960(%rsp), %rcx
	addq	$256, %rbp
	movdqa	1592(%rsp), %xmm5
	addq	$256, %rbx
	movdqa	1608(%rsp), %xmm6
	addq	$256, %rdx
	movq	%rax, (%rcx,%rsi,8)
	movq	-72(%rsp), %rax
	addq	$1, %rsi
	addq	$256, %r11
	movdqa	1624(%rsp), %xmm4
	movdqa	1672(%rsp), %xmm7
	movups	%xmm5, (%rax)
	addq	$256, %rax
	movdqa	1640(%rsp), %xmm5
	movdqa	1752(%rsp), %xmm2
	movdqa	1768(%rsp), %xmm3
	movups	%xmm6, -240(%rax)
	movdqa	1656(%rsp), %xmm6
	movups	%xmm4, -224(%rax)
	movdqa	1688(%rsp), %xmm4
	movups	%xmm5, -208(%rax)
	movdqa	1704(%rsp), %xmm5
	movups	%xmm6, -192(%rax)
	movdqa	1720(%rsp), %xmm6
	movups	%xmm7, -176(%rax)
	movdqa	1736(%rsp), %xmm7
	movups	%xmm4, -160(%rax)
	movdqa	1784(%rsp), %xmm4
	movups	%xmm5, -144(%rax)
	movdqa	1800(%rsp), %xmm5
	movups	%xmm7, -112(%rax)
	movups	%xmm6, -128(%rax)
	movups	%xmm2, -96(%rax)
	movups	%xmm3, -80(%rax)
	movups	%xmm4, -64(%rax)
	movups	%xmm5, -48(%rax)
	movdqa	1816(%rsp), %xmm6
	movdqa	1832(%rsp), %xmm7
	subq	$64, -80(%rsp)
	movups	%xmm6, -32(%rax)
	movups	%xmm7, -16(%rax)
	movq	%rsi, -112(%rsp)
	movq	%rax, -72(%rsp)
	cmpq	%rsi, 16(%rsp)
	jne	.L23
.L1:
	addq	$1856, %rsp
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
