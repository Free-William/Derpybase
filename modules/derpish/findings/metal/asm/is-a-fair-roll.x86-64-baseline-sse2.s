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
	movq	56(%rsp), %rax
	movq	%rsi, -24(%rsp)
	movq	%rcx, -16(%rsp)
	movq	%r9, -8(%rsp)
	testq	%rax, %rax
	jle	.L1
	movq	%rdx, %r11
	movq	%rax, %r13
	leaq	-64(%rax), %rdx
	movq	%rdi, %r10
	leaq	-1(%rax), %rax
	movq	%r8, %rbx
	andq	$-64, %rax
	subq	%rax, %rdx
	xorl	%eax, %eax
	movq	%rdx, -32(%rsp)
	.p2align 4,,10
	.p2align 3
.L10:
	movl	%r13d, %ecx
	movl	$1, %r12d
	movq	-8(%rsp), %rdi
	movq	$-1, %rdx
	salq	%cl, %r12
	subq	$1, %r12
	cmpq	$64, %r13
	cmovge	%rdx, %r12
	movq	-24(%rsp), %rdx
	xorl	%ecx, %ecx
	movq	(%rdx,%rax,8), %r14
	movq	-16(%rsp), %rdx
	movq	(%rdx,%rax,8), %r15
	movq	(%rdi,%rax,8), %rdx
	andq	%r12, %r14
	xorl	%edi, %edi
	andq	%r12, %r15
	andq	%r12, %rdx
	.p2align 4,,10
	.p2align 3
.L4:
	movl	(%r10,%rcx,4), %r9d
	xorl	%esi, %esi
	testl	%r9d, %r9d
	setg	%sil
	salq	%cl, %rsi
	addq	$1, %rcx
	orq	%rsi, %rdi
	cmpq	$64, %rcx
	jne	.L4
	andq	%r14, %rdi
	xorl	%ecx, %ecx
	movq	%rdi, -48(%rsp)
	xorl	%edi, %edi
	.p2align 4,,10
	.p2align 3
.L5:
	xorl	%esi, %esi
	cmpl	$6, (%r10,%rcx,4)
	setle	%sil
	salq	%cl, %rsi
	addq	$1, %rcx
	orq	%rsi, %rdi
	cmpq	$64, %rcx
	jne	.L5
	xorl	%ecx, %ecx
	xorl	%r9d, %r9d
	.p2align 4,,10
	.p2align 3
.L6:
	movl	(%r11,%rcx,4), %r8d
	xorl	%esi, %esi
	testl	%r8d, %r8d
	setg	%sil
	salq	%cl, %rsi
	addq	$1, %rcx
	orq	%rsi, %r9
	cmpq	$64, %rcx
	jne	.L6
	andq	%r15, %r9
	xorl	%ecx, %ecx
	xorl	%r8d, %r8d
	.p2align 4,,10
	.p2align 3
.L7:
	xorl	%esi, %esi
	cmpl	$10, (%r11,%rcx,4)
	setle	%sil
	salq	%cl, %rsi
	addq	$1, %rcx
	orq	%rsi, %r8
	cmpq	$64, %rcx
	jne	.L7
	xorl	%ecx, %ecx
	xorl	%esi, %esi
	.p2align 4,,10
	.p2align 3
.L8:
	xorl	%ebp, %ebp
	cmpl	$0, (%rbx,%rcx,4)
	setg	%bpl
	salq	%cl, %rbp
	addq	$1, %rcx
	orq	%rbp, %rsi
	cmpq	$64, %rcx
	jne	.L8
	movq	%r12, -40(%rsp)
	andq	%rdx, %rsi
	xorl	%ecx, %ecx
	xorl	%ebp, %ebp
	.p2align 4,,10
	.p2align 3
.L9:
	xorl	%r12d, %r12d
	cmpl	$10, (%rbx,%rcx,4)
	setle	%r12b
	salq	%cl, %r12
	addq	$1, %rcx
	orq	%r12, %rbp
	cmpq	$64, %rcx
	jne	.L9
	andq	%r9, %r8
	andq	-48(%rsp), %rdi
	movq	-40(%rsp), %r12
	andq	%rbp, %rsi
	movq	%r8, %r9
	movq	%rdi, %rcx
	andq	%r8, %rdx
	subq	$64, %r13
	notq	%r9
	notq	%rcx
	addq	$256, %rbx
	addq	$256, %r11
	andq	%r15, %r9
	andq	%r14, %rcx
	movq	72(%rsp), %r14
	addq	$256, %r10
	orq	%r9, %rdx
	orq	%r9, %rsi
	andq	%rdi, %rdx
	andq	%r8, %rsi
	orq	%rcx, %rdx
	orq	%rcx, %rsi
	andq	%r12, %rdx
	andq	%rdi, %r12
	movq	%rdx, (%r14,%rax,8)
	movq	64(%rsp), %rdx
	andq	%r12, %rsi
	movq	%rsi, (%rdx,%rax,8)
	movq	-32(%rsp), %rdx
	addq	$1, %rax
	cmpq	%rdx, %r13
	jne	.L10
.L1:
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
