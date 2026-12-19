	.text
	.file	"k.c"
	.globl	derpish                         // -- Begin function derpish
	.p2align	2
	.type	derpish,@function
derpish:                                // @derpish
// %bb.0:
	subs	x10, x6, #1
	b.lt	.LBB0_16
// %bb.1:
	stp	x22, x21, [sp, #-32]!           // 16-byte Folded Spill
	ptrue	p0.d
	index	z0.d, #0, #1
	cntd	x8
	mov	z1.d, x8
	mov	z2.d, #0                        // =0x0
	ldr	x9, [sp, #32]
	lsr	x10, x10, #6
	mov	x14, xzr
	mov	x12, xzr
	mov	x11, #-1                        // =0xffffffffffffffff
	stp	x20, x19, [sp, #16]             // 16-byte Folded Spill
.LBB0_2:                                // =>This Loop Header: Depth=1
                                        //     Child Loop BB0_3 Depth 2
                                        //     Child Loop BB0_5 Depth 2
                                        //     Child Loop BB0_7 Depth 2
                                        //     Child Loop BB0_9 Depth 2
                                        //     Child Loop BB0_11 Depth 2
                                        //     Child Loop BB0_13 Depth 2
	sub	x14, x6, x14
	lsl	x13, x12, #3
	mov	z4.d, z0.d
	lsl	x15, x11, x14
	cmp	x14, #63
	mov	z3.d, z2.d
	ldr	x18, [x3, x13]
	ldr	x19, [x1, x13]
	ldr	x14, [x5, x13]
	csinv	x17, x11, x15, gt
	mov	x16, xzr
	and	x15, x18, x17
.LBB0_3:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1sw	{ z5.d }, p0/z, [x0, x16, lsl #2]
	add	x16, x16, x8
	cmpgt	p1.d, p0/z, z5.d, #0
	cmp	x16, #64
	mov	z5.d, p1/z, #1                  // =0x1
	lsl	z5.d, p0/m, z5.d, z4.d
	add	z4.d, z4.d, z1.d
	orr	z3.d, z5.d, z3.d
	b.ne	.LBB0_3
// %bb.4:                               //   in Loop: Header=BB0_2 Depth=1
	orv	d3, p0, z3.d
	mov	z4.d, z0.d
	mov	x18, xzr
	fmov	x16, d3
	mov	z3.d, z2.d
.LBB0_5:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1sw	{ z5.d }, p0/z, [x0, x18, lsl #2]
	add	x18, x18, x8
	cmplt	p1.d, p0/z, z5.d, #7
	cmp	x18, #64
	mov	z5.d, p1/z, #1                  // =0x1
	lsl	z5.d, p0/m, z5.d, z4.d
	add	z4.d, z4.d, z1.d
	orr	z3.d, z5.d, z3.d
	b.ne	.LBB0_5
// %bb.6:                               //   in Loop: Header=BB0_2 Depth=1
	orv	d3, p0, z3.d
	mov	z4.d, z0.d
	mov	x20, xzr
	and	x17, x19, x17
	fmov	x18, d3
	mov	z3.d, z2.d
.LBB0_7:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1sw	{ z5.d }, p0/z, [x2, x20, lsl #2]
	add	x20, x20, x8
	cmpgt	p1.d, p0/z, z5.d, #0
	cmp	x20, #64
	mov	z5.d, p1/z, #1                  // =0x1
	lsl	z5.d, p0/m, z5.d, z4.d
	add	z4.d, z4.d, z1.d
	orr	z3.d, z5.d, z3.d
	b.ne	.LBB0_7
// %bb.8:                               //   in Loop: Header=BB0_2 Depth=1
	orv	d3, p0, z3.d
	mov	z4.d, z0.d
	mov	x20, xzr
	fmov	x19, d3
	mov	z3.d, z2.d
.LBB0_9:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1sw	{ z5.d }, p0/z, [x2, x20, lsl #2]
	add	x20, x20, x8
	cmplt	p1.d, p0/z, z5.d, #11
	cmp	x20, #64
	mov	z5.d, p1/z, #1                  // =0x1
	lsl	z5.d, p0/m, z5.d, z4.d
	add	z4.d, z4.d, z1.d
	orr	z3.d, z5.d, z3.d
	b.ne	.LBB0_9
// %bb.10:                              //   in Loop: Header=BB0_2 Depth=1
	orv	d3, p0, z3.d
	mov	z4.d, z0.d
	mov	x20, xzr
	fmov	x21, d3
	mov	z3.d, z2.d
.LBB0_11:                               //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1sw	{ z5.d }, p0/z, [x4, x20, lsl #2]
	add	x20, x20, x8
	cmpgt	p1.d, p0/z, z5.d, #0
	cmp	x20, #64
	mov	z5.d, p1/z, #1                  // =0x1
	lsl	z5.d, p0/m, z5.d, z4.d
	add	z4.d, z4.d, z1.d
	orr	z3.d, z5.d, z3.d
	b.ne	.LBB0_11
// %bb.12:                              //   in Loop: Header=BB0_2 Depth=1
	orv	d3, p0, z3.d
	mov	z4.d, z0.d
	mov	x22, xzr
	fmov	x20, d3
	mov	z3.d, z2.d
.LBB0_13:                               //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1sw	{ z5.d }, p0/z, [x4, x22, lsl #2]
	add	x22, x22, x8
	cmplt	p1.d, p0/z, z5.d, #11
	cmp	x22, #64
	mov	z5.d, p1/z, #1                  // =0x1
	lsl	z5.d, p0/m, z5.d, z4.d
	add	z4.d, z4.d, z1.d
	orr	z3.d, z5.d, z3.d
	b.ne	.LBB0_13
// %bb.14:                              //   in Loop: Header=BB0_2 Depth=1
	and	x19, x19, x21
	orv	d3, p0, z3.d
	and	x16, x16, x18
	and	x18, x19, x15
	and	x16, x16, x17
	cmp	x12, x10
	and	x19, x18, x14
	eor	x15, x18, x15
	and	x14, x16, x14
	orr	x15, x19, x15
	eor	x17, x16, x17
	add	x12, x12, #1
	and	x15, x15, x16
	and	x16, x14, x18
	fmov	x14, d3
	orr	x15, x15, x17
	add	x0, x0, #256
	add	x2, x2, #256
	add	x4, x4, #256
	str	x15, [x9, x13]
	and	x17, x20, x14
	lsl	x14, x12, #6
	and	x15, x17, x16
	str	x15, [x7, x13]
	b.ne	.LBB0_2
// %bb.15:
	ldp	x20, x19, [sp, #16]             // 16-byte Folded Reload
	ldp	x22, x21, [sp], #32             // 16-byte Folded Reload
.LBB0_16:
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        // -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
