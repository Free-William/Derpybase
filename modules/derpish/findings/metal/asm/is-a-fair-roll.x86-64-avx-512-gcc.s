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
	movq	56(%rsp), %r15
	testq	%r15, %r15
	jle	.L19
	leaq	-1(%r15), %rax
	movq	%rdx, %rbx
	leaq	-64(%r15), %rdx
	movq	%r8, %rbp
	andq	$-64, %rax
	vmovq	%r9, %xmm4
	xorl	%r14d, %r14d
	movq	%rdi, %r9
	subq	%rax, %rdx
	vmovq	%rsi, %xmm2
	vmovq	%rcx, %xmm3
	movq	%rdx, -8(%rsp)
	.p2align 4,,10
	.p2align 3
.L10:
	movl	$1, %eax
	vmovq	%xmm3, %rdi
	shlx	%r15, %rax, %r12
	movq	$-1, %rax
	subq	$1, %r12
	cmpq	$64, %r15
	cmovge	%rax, %r12
	vmovq	%xmm2, %rax
	xorl	%ecx, %ecx
	xorl	%r11d, %r11d
	movq	(%rax,%r14,8), %r13
	movq	(%rdi,%r14,8), %rax
	vmovq	%xmm4, %rdi
	andq	%r12, %rax
	andq	%r12, %r13
	vmovq	%rax, %xmm1
	movq	(%rdi,%r14,8), %rax
	andq	%r12, %rax
	movq	%rax, -16(%rsp)
	.p2align 4,,10
	.p2align 3
.L4:
	movl	(%r9,%rcx,4), %r8d
	xorl	%eax, %eax
	testl	%r8d, %r8d
	setg	%al
	shlx	%rcx, %rax, %rax
	addq	$1, %rcx
	orq	%rax, %r11
	cmpq	$64, %rcx
	jne	.L4
	andq	%r13, %r11
	xorl	%ecx, %ecx
	xorl	%esi, %esi
	.p2align 4,,10
	.p2align 3
.L5:
	xorl	%eax, %eax
	cmpl	$6, (%r9,%rcx,4)
	setle	%al
	shlx	%rcx, %rax, %rax
	addq	$1, %rcx
	orq	%rax, %rsi
	cmpq	$64, %rcx
	jne	.L5
	xorl	%ecx, %ecx
	xorl	%r10d, %r10d
	.p2align 4,,10
	.p2align 3
.L6:
	movl	(%rbx,%rcx,4), %edi
	xorl	%eax, %eax
	testl	%edi, %edi
	setg	%al
	shlx	%rcx, %rax, %rax
	addq	$1, %rcx
	orq	%rax, %r10
	cmpq	$64, %rcx
	jne	.L6
	vmovq	%xmm1, %rax
	xorl	%edi, %edi
	andq	%rax, %r10
	xorl	%eax, %eax
	.p2align 4,,10
	.p2align 3
.L7:
	xorl	%edx, %edx
	cmpl	$10, (%rbx,%rax,4)
	setle	%dl
	shlx	%rax, %rdx, %rdx
	addq	$1, %rax
	orq	%rdx, %rdi
	cmpq	$64, %rax
	jne	.L7
	xorl	%eax, %eax
	xorl	%r8d, %r8d
	.p2align 4,,10
	.p2align 3
.L8:
	movl	0(%rbp,%rax,4), %ecx
	xorl	%edx, %edx
	testl	%ecx, %ecx
	setg	%dl
	shlx	%rax, %rdx, %rdx
	addq	$1, %rax
	orq	%rdx, %r8
	cmpq	$64, %rax
	jne	.L8
	andq	-16(%rsp), %r8
	xorl	%eax, %eax
	xorl	%ecx, %ecx
	.p2align 4,,10
	.p2align 3
.L9:
	xorl	%edx, %edx
	cmpl	$10, 0(%rbp,%rax,4)
	setle	%dl
	shlx	%rax, %rdx, %rdx
	addq	$1, %rax
	orq	%rdx, %rcx
	cmpq	$64, %rax
	jne	.L9
	andq	%r10, %rdi
	movq	-16(%rsp), %r10
	andq	%r11, %rsi
	andq	%r8, %rcx
	vmovq	%xmm1, %rax
	movq	72(%rsp), %r11
	subq	$64, %r15
	addq	$256, %rbp
	andq	%rdi, %r10
	andn	%rax, %rdi, %rdx
	orq	%rdx, %rcx
	andn	%r13, %rsi, %rax
	orq	%rdx, %r10
	andq	%rdi, %rcx
	movq	64(%rsp), %rdi
	addq	$256, %rbx
	andq	%rsi, %r10
	addq	$256, %r9
	orq	%rax, %r10
	orq	%rcx, %rax
	andq	%r12, %r10
	andq	%rsi, %r12
	andq	%r12, %rax
	movq	%r10, (%r11,%r14,8)
	movq	%rax, (%rdi,%r14,8)
	movq	-8(%rsp), %rax
	addq	$1, %r14
	cmpq	%rax, %r15
	jne	.L10
.L19:
	popq	%rbx
	popq	%rbp
	popq	%r12
	popq	%r13
	popq	%r14
	popq	%r15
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
