	.text
	.file	"is-a-fair-roll-k.c"
	.globl	derpish                         // -- Begin function derpish
	.p2align	2
	.type	derpish,@function
derpish:                                // @derpish
// %bb.0:
	subs	x9, x6, #1
	b.lt	.LBB0_16
// %bb.1:
	str	x21, [sp, #-32]!                // 8-byte Folded Spill
	ptrue	p0.d
	index	z0.d, #0, #1
	cntd	x8
	mov	z1.d, x8
	mov	z2.d, #0                        // =0x0
	ldr	x8, [sp, #32]
	lsr	x9, x9, #6
	mov	x13, xzr
	mov	x11, xzr
	mov	x10, #-1                        // =0xffffffffffffffff
	stp	x20, x19, [sp, #16]             // 16-byte Folded Spill
.LBB0_2:                                // =>This Loop Header: Depth=1
                                        //     Child Loop BB0_3 Depth 2
                                        //     Child Loop BB0_5 Depth 2
                                        //     Child Loop BB0_7 Depth 2
                                        //     Child Loop BB0_9 Depth 2
                                        //     Child Loop BB0_11 Depth 2
                                        //     Child Loop BB0_13 Depth 2
	sub	x13, x6, x13
	lsl	x12, x11, #3
	mov	z4.d, z0.d
	lsl	x14, x10, x13
	cmp	x13, #63
	mov	z3.d, z2.d
	ldr	x17, [x3, x12]
	ldr	x18, [x1, x12]
	ldr	x13, [x5, x12]
	csinv	x16, x10, x14, gt
	mov	x15, xzr
	and	x14, x17, x16
.LBB0_3:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1sw	{ z5.d }, p0/z, [x0, x15, lsl #2]
	incd	x15
	cmpgt	p1.d, p0/z, z5.d, #0
	cmp	x15, #64
	mov	z5.d, p1/z, #1                  // =0x1
	lsl	z5.d, p0/m, z5.d, z4.d
	add	z4.d, z4.d, z1.d
	orr	z3.d, z5.d, z3.d
	b.ne	.LBB0_3
// %bb.4:                               //   in Loop: Header=BB0_2 Depth=1
	orv	d3, p0, z3.d
	mov	z4.d, z0.d
	mov	x17, xzr
	fmov	x15, d3
	mov	z3.d, z2.d
.LBB0_5:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1sw	{ z5.d }, p0/z, [x0, x17, lsl #2]
	incd	x17
	cmplt	p1.d, p0/z, z5.d, #7
	cmp	x17, #64
	mov	z5.d, p1/z, #1                  // =0x1
	lsl	z5.d, p0/m, z5.d, z4.d
	add	z4.d, z4.d, z1.d
	orr	z3.d, z5.d, z3.d
	b.ne	.LBB0_5
// %bb.6:                               //   in Loop: Header=BB0_2 Depth=1
	orv	d3, p0, z3.d
	mov	z4.d, z0.d
	mov	x19, xzr
	and	x16, x18, x16
	fmov	x17, d3
	mov	z3.d, z2.d
.LBB0_7:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1sw	{ z5.d }, p0/z, [x2, x19, lsl #2]
	incd	x19
	cmpgt	p1.d, p0/z, z5.d, #0
	cmp	x19, #64
	mov	z5.d, p1/z, #1                  // =0x1
	lsl	z5.d, p0/m, z5.d, z4.d
	add	z4.d, z4.d, z1.d
	orr	z3.d, z5.d, z3.d
	b.ne	.LBB0_7
// %bb.8:                               //   in Loop: Header=BB0_2 Depth=1
	orv	d3, p0, z3.d
	mov	z4.d, z0.d
	mov	x19, xzr
	fmov	x18, d3
	mov	z3.d, z2.d
.LBB0_9:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1sw	{ z5.d }, p0/z, [x2, x19, lsl #2]
	incd	x19
	cmplt	p1.d, p0/z, z5.d, #11
	cmp	x19, #64
	mov	z5.d, p1/z, #1                  // =0x1
	lsl	z5.d, p0/m, z5.d, z4.d
	add	z4.d, z4.d, z1.d
	orr	z3.d, z5.d, z3.d
	b.ne	.LBB0_9
// %bb.10:                              //   in Loop: Header=BB0_2 Depth=1
	orv	d3, p0, z3.d
	mov	z4.d, z0.d
	mov	x19, xzr
	fmov	x20, d3
	mov	z3.d, z2.d
.LBB0_11:                               //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1sw	{ z5.d }, p0/z, [x4, x19, lsl #2]
	incd	x19
	cmpgt	p1.d, p0/z, z5.d, #0
	cmp	x19, #64
	mov	z5.d, p1/z, #1                  // =0x1
	lsl	z5.d, p0/m, z5.d, z4.d
	add	z4.d, z4.d, z1.d
	orr	z3.d, z5.d, z3.d
	b.ne	.LBB0_11
// %bb.12:                              //   in Loop: Header=BB0_2 Depth=1
	orv	d3, p0, z3.d
	mov	z4.d, z0.d
	mov	x21, xzr
	fmov	x19, d3
	mov	z3.d, z2.d
.LBB0_13:                               //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1sw	{ z5.d }, p0/z, [x4, x21, lsl #2]
	incd	x21
	cmplt	p1.d, p0/z, z5.d, #11
	cmp	x21, #64
	mov	z5.d, p1/z, #1                  // =0x1
	lsl	z5.d, p0/m, z5.d, z4.d
	add	z4.d, z4.d, z1.d
	orr	z3.d, z5.d, z3.d
	b.ne	.LBB0_13
// %bb.14:                              //   in Loop: Header=BB0_2 Depth=1
	and	x18, x18, x20
	orv	d3, p0, z3.d
	and	x15, x15, x17
	and	x17, x18, x14
	and	x15, x15, x16
	cmp	x11, x9
	and	x18, x17, x13
	eor	x14, x17, x14
	and	x13, x15, x13
	orr	x14, x18, x14
	eor	x16, x15, x16
	add	x11, x11, #1
	and	x14, x14, x15
	and	x15, x13, x17
	fmov	x13, d3
	orr	x14, x14, x16
	add	x0, x0, #256
	add	x2, x2, #256
	add	x4, x4, #256
	str	x14, [x8, x12]
	and	x16, x19, x13
	lsl	x13, x11, #6
	and	x14, x16, x15
	str	x14, [x7, x12]
	b.ne	.LBB0_2
// %bb.15:
	ldp	x20, x19, [sp, #16]             // 16-byte Folded Reload
	ldr	x21, [sp], #32                  // 8-byte Folded Reload
.LBB0_16:
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        // -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
