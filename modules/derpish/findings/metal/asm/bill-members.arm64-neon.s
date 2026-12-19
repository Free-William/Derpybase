	.text
	.file	"bill-members-k.c"
	.globl	derpish                         // -- Begin function derpish
	.p2align	2
	.type	derpish,@function
derpish:                                // @derpish
// %bb.0:
	subs	x8, x2, #1
	b.lt	.LBB0_3
// %bb.1:
	lsr	x8, x8, #6
	add	x9, x0, #128
	add	x10, x5, #128
	mov	x11, #-1                        // =0xffffffffffffffff
	add	x8, x8, #1
.LBB0_2:                                // =>This Inner Loop Header: Depth=1
	ldur	w12, [x9, #-128]
	cmp	x2, #63
	sub	x8, x8, #1
	ldr	x14, [x1], #8
	stur	w12, [x10, #-128]
	ldur	w12, [x9, #-124]
	stur	w12, [x10, #-124]
	ldur	w12, [x9, #-120]
	stur	w12, [x10, #-120]
	ldur	w12, [x9, #-116]
	stur	w12, [x10, #-116]
	ldur	w12, [x9, #-112]
	stur	w12, [x10, #-112]
	ldur	w12, [x9, #-108]
	stur	w12, [x10, #-108]
	ldur	w12, [x9, #-104]
	stur	w12, [x10, #-104]
	ldur	w12, [x9, #-100]
	stur	w12, [x10, #-100]
	ldur	w12, [x9, #-96]
	stur	w12, [x10, #-96]
	ldur	w12, [x9, #-92]
	stur	w12, [x10, #-92]
	ldur	w12, [x9, #-88]
	stur	w12, [x10, #-88]
	ldur	w12, [x9, #-84]
	stur	w12, [x10, #-84]
	ldur	w12, [x9, #-80]
	stur	w12, [x10, #-80]
	ldur	w12, [x9, #-76]
	stur	w12, [x10, #-76]
	ldur	w12, [x9, #-72]
	stur	w12, [x10, #-72]
	ldur	w12, [x9, #-68]
	stur	w12, [x10, #-68]
	ldur	w12, [x9, #-64]
	stur	w12, [x10, #-64]
	ldur	w12, [x9, #-60]
	stur	w12, [x10, #-60]
	ldur	w12, [x9, #-56]
	stur	w12, [x10, #-56]
	ldur	w12, [x9, #-52]
	stur	w12, [x10, #-52]
	ldur	w12, [x9, #-48]
	stur	w12, [x10, #-48]
	ldur	w12, [x9, #-44]
	stur	w12, [x10, #-44]
	ldur	w12, [x9, #-40]
	stur	w12, [x10, #-40]
	ldur	w12, [x9, #-36]
	stur	w12, [x10, #-36]
	ldur	w12, [x9, #-32]
	stur	w12, [x10, #-32]
	ldur	w12, [x9, #-28]
	stur	w12, [x10, #-28]
	ldur	w12, [x9, #-24]
	stur	w12, [x10, #-24]
	ldur	w12, [x9, #-20]
	stur	w12, [x10, #-20]
	ldur	w12, [x9, #-16]
	stur	w12, [x10, #-16]
	ldur	w12, [x9, #-12]
	stur	w12, [x10, #-12]
	ldur	w12, [x9, #-8]
	stur	w12, [x10, #-8]
	ldur	w12, [x9, #-4]
	stur	w12, [x10, #-4]
	ldr	w12, [x9]
	str	w12, [x10]
	ldr	w12, [x9, #4]
	str	w12, [x10, #4]
	ldr	w12, [x9, #8]
	str	w12, [x10, #8]
	ldr	w12, [x9, #12]
	str	w12, [x10, #12]
	ldr	w12, [x9, #16]
	str	w12, [x10, #16]
	ldr	w12, [x9, #20]
	str	w12, [x10, #20]
	ldr	w12, [x9, #24]
	str	w12, [x10, #24]
	ldr	w12, [x9, #28]
	str	w12, [x10, #28]
	ldr	w12, [x9, #32]
	str	w12, [x10, #32]
	ldr	w12, [x9, #36]
	str	w12, [x10, #36]
	ldr	w12, [x9, #40]
	str	w12, [x10, #40]
	ldr	w12, [x9, #44]
	str	w12, [x10, #44]
	ldr	w12, [x9, #48]
	str	w12, [x10, #48]
	ldr	w12, [x9, #52]
	str	w12, [x10, #52]
	ldr	w12, [x9, #56]
	str	w12, [x10, #56]
	ldr	w12, [x9, #60]
	str	w12, [x10, #60]
	ldr	w12, [x9, #64]
	str	w12, [x10, #64]
	ldr	w12, [x9, #68]
	str	w12, [x10, #68]
	ldr	w12, [x9, #72]
	str	w12, [x10, #72]
	ldr	w12, [x9, #76]
	str	w12, [x10, #76]
	ldr	w12, [x9, #80]
	str	w12, [x10, #80]
	ldr	w12, [x9, #84]
	str	w12, [x10, #84]
	ldr	w12, [x9, #88]
	str	w12, [x10, #88]
	ldr	w12, [x9, #92]
	str	w12, [x10, #92]
	ldr	w12, [x9, #96]
	str	w12, [x10, #96]
	ldr	w12, [x9, #100]
	str	w12, [x10, #100]
	ldr	w12, [x9, #104]
	str	w12, [x10, #104]
	ldr	w12, [x9, #108]
	str	w12, [x10, #108]
	ldr	w12, [x9, #112]
	str	w12, [x10, #112]
	ldr	w12, [x9, #116]
	str	w12, [x10, #116]
	lsl	x12, x11, x2
	sub	x2, x2, #64
	ldr	w13, [x9, #120]
	csinv	x12, x11, x12, gt
	str	w13, [x10, #120]
	and	x12, x14, x12
	ldr	w13, [x9, #124]
	add	x9, x9, #256
	str	x12, [x4], #8
	str	w13, [x10, #124]
	add	x10, x10, #256
	cbnz	x8, .LBB0_2
.LBB0_3:
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        // -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
