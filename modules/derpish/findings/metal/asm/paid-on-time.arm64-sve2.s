	.text
	.file	"paid-on-time-k.c"
	.globl	derpish                         // -- Begin function derpish
	.p2align	2
	.type	derpish,@function
derpish:                                // @derpish
// %bb.0:
	subs	x9, x4, #1
	b.lt	.LBB0_5
// %bb.1:
	ptrue	p0.d
	index	z0.d, #0, #1
	cntd	x10
	mov	z1.d, x10
	mov	z2.d, #0                        // =0x0
	lsr	x9, x9, #6
	mov	x13, xzr
	mov	x8, xzr
	mov	x10, #-1                        // =0xffffffffffffffff
.LBB0_2:                                // =>This Loop Header: Depth=1
                                        //     Child Loop BB0_3 Depth 2
	sub	x13, x4, x13
	lsl	x11, x8, #3
	mov	z4.d, z0.d
	lsl	x14, x10, x13
	cmp	x13, #63
	mov	z3.d, z2.d
	ldr	x15, [x1, x11]
	ldr	x13, [x3, x11]
	mov	x12, xzr
	csinv	x14, x10, x14, gt
	and	x14, x15, x14
.LBB0_3:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1sw	{ z5.d }, p0/z, [x0, x12, lsl #2]
	ld1sw	{ z6.d }, p0/z, [x2, x12, lsl #2]
	incd	x12
	cmpgt	p1.d, p0/z, z6.d, z5.d
	cmp	x12, #64
	mov	z5.d, p1/z, #1                  // =0x1
	lsl	z5.d, p0/m, z5.d, z4.d
	add	z4.d, z4.d, z1.d
	orr	z3.d, z5.d, z3.d
	b.ne	.LBB0_3
// %bb.4:                               //   in Loop: Header=BB0_2 Depth=1
	orv	d3, p0, z3.d
	and	x12, x14, x13
	cmp	x8, x9
	add	x8, x8, #1
	add	x0, x0, #256
	add	x2, x2, #256
	lsl	x13, x8, #6
	str	x12, [x6, x11]
	fmov	x14, d3
	bic	x12, x12, x14
	str	x12, [x5, x11]
	b.ne	.LBB0_2
.LBB0_5:
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        // -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
