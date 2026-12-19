	.text
	.file	"on-time-with-a-note-k.c"
	.globl	derpish                         // -- Begin function derpish
	.p2align	2
	.type	derpish,@function
derpish:                                // @derpish
// %bb.0:
	subs	x10, x6, #1
	b.lt	.LBB0_7
// %bb.1:
	ptrue	p0.d
	index	z0.d, #0, #1
	cntd	x9
	mov	z1.d, x9
	mov	z2.d, #0                        // =0x0
	ldr	x9, [sp]
	lsr	x10, x10, #6
	mov	x13, xzr
	mov	x8, xzr
	mov	x11, #-1                        // =0xffffffffffffffff
.LBB0_2:                                // =>This Loop Header: Depth=1
                                        //     Child Loop BB0_3 Depth 2
                                        //     Child Loop BB0_5 Depth 2
	sub	x13, x6, x13
	lsl	x12, x8, #3
	mov	z4.d, z0.d
	lsl	x16, x11, x13
	mov	z3.d, z2.d
	cmp	x13, #63
	ldr	x15, [x1, x12]
	ldr	x17, [x3, x12]
	mov	x14, xzr
	csinv	x13, x11, x16, gt
.LBB0_3:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1sw	{ z5.d }, p0/z, [x0, x14, lsl #2]
	ld1sw	{ z6.d }, p0/z, [x2, x14, lsl #2]
	incd	x14
	cmpgt	p1.d, p0/z, z6.d, z5.d
	cmp	x14, #64
	mov	z5.d, p1/z, #1                  // =0x1
	lsl	z5.d, p0/m, z5.d, z4.d
	add	z4.d, z4.d, z1.d
	orr	z3.d, z5.d, z3.d
	b.ne	.LBB0_3
// %bb.4:                               //   in Loop: Header=BB0_2 Depth=1
	orv	d3, p0, z3.d
	and	x14, x15, x17
	mov	z4.d, z0.d
	and	x14, x14, x13
	ldr	x17, [x5, x8, lsl #3]
	mov	x16, xzr
	fmov	x15, d3
	mov	z3.d, z2.d
	and	x15, x14, x15
.LBB0_5:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1sw	{ z5.d }, p0/z, [x4, x16, lsl #2]
	incd	x16
	cmplt	p1.d, p0/z, z5.d, #2
	cmp	x16, #64
	mov	z5.d, p1/z, #1                  // =0x1
	lsl	z5.d, p0/m, z5.d, z4.d
	add	z4.d, z4.d, z1.d
	orr	z3.d, z5.d, z3.d
	b.ne	.LBB0_5
// %bb.6:                               //   in Loop: Header=BB0_2 Depth=1
	orv	d3, p0, z3.d
	and	x16, x17, x13
	cmp	x8, x10
	eor	x18, x16, x13
	add	x8, x8, #1
	add	x0, x0, #256
	add	x2, x2, #256
	add	x4, x4, #256
	fmov	x17, d3
	and	x16, x17, x16
	orr	x16, x16, x18
	eor	x13, x16, x13
	orr	x16, x16, x14
	str	x16, [x9, x12]
	bic	x15, x13, x15
	lsl	x13, x8, #6
	and	x14, x15, x14
	str	x14, [x7, x12]
	b.ne	.LBB0_2
.LBB0_7:
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        // -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
