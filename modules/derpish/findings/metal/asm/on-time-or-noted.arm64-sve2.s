	.text
	.file	"on-time-or-noted-k.c"
	.globl	derpish                         // -- Begin function derpish
	.p2align	2
	.type	derpish,@function
derpish:                                // @derpish
// %bb.0:
	subs	x10, x6, #1
	b.lt	.LBB0_12
// %bb.1:
	str	x21, [sp, #-32]!                // 8-byte Folded Spill
	ptrue	p0.d
	index	z0.d, #0, #1
	cntd	x9
	mov	z1.d, x9
	mov	z2.d, #0                        // =0x0
	ldr	x9, [sp, #32]
	lsr	x10, x10, #6
	mov	x13, xzr
	mov	x8, xzr
	mov	x11, #-1                        // =0xffffffffffffffff
	stp	x20, x19, [sp, #16]             // 16-byte Folded Spill
.LBB0_2:                                // =>This Loop Header: Depth=1
                                        //     Child Loop BB0_3 Depth 2
                                        //     Child Loop BB0_5 Depth 2
                                        //     Child Loop BB0_7 Depth 2
                                        //     Child Loop BB0_9 Depth 2
	sub	x13, x6, x13
	lsl	x12, x8, #3
	mov	z4.d, z0.d
	lsl	x17, x11, x13
	mov	z3.d, z2.d
	cmp	x13, #63
	ldr	x15, [x1, x12]
	ldr	x16, [x3, x12]
	mov	x14, xzr
	csinv	x13, x11, x17, gt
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
	and	x14, x15, x16
	ldr	x18, [x5, x8, lsl #3]
	and	x14, x14, x13
	mov	z4.d, z0.d
	mov	x17, xzr
	and	x16, x18, x13
	fmov	x15, d3
	mov	z3.d, z2.d
	and	x19, x14, x15
	mvn	x15, x19
.LBB0_5:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z5.d }, p0/z, [x4, x17, lsl #2]
	incd	x17
	cmp	x17, #64
	cnot	z5.d, p0/m, z5.d
	lsl	z5.d, p0/m, z5.d, z4.d
	add	z4.d, z4.d, z1.d
	orr	z3.d, z5.d, z3.d
	b.ne	.LBB0_5
// %bb.6:                               //   in Loop: Header=BB0_2 Depth=1
	orv	d3, p0, z3.d
	mov	z4.d, z0.d
	mov	x20, xzr
	eor	x17, x19, x14
	mvn	x19, x18
	fmov	x21, d3
	mov	z3.d, z2.d
	bic	x18, x21, x18
.LBB0_7:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z5.d }, p0/z, [x4, x20, lsl #2]
	incd	x20
	cmp	x20, #64
	cnot	z5.d, p0/m, z5.d
	lsl	z5.d, p0/m, z5.d, z4.d
	add	z4.d, z4.d, z1.d
	orr	z3.d, z5.d, z3.d
	b.ne	.LBB0_7
// %bb.8:                               //   in Loop: Header=BB0_2 Depth=1
	orv	d3, p0, z3.d
	mov	z4.d, z0.d
	mov	x21, xzr
	fmov	x20, d3
	mov	z3.d, z2.d
.LBB0_9:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1sw	{ z5.d }, p0/z, [x4, x21, lsl #2]
	incd	x21
	cmplt	p1.d, p0/z, z5.d, #2
	cmp	x21, #64
	mov	z5.d, p1/z, #1                  // =0x1
	lsl	z5.d, p0/m, z5.d, z4.d
	add	z4.d, z4.d, z1.d
	orr	z3.d, z5.d, z3.d
	b.ne	.LBB0_9
// %bb.10:                              //   in Loop: Header=BB0_2 Depth=1
	orv	d3, p0, z3.d
	and	x19, x20, x19
	cmp	x8, x10
	add	x8, x8, #1
	add	x0, x0, #256
	add	x2, x2, #256
	add	x4, x4, #256
	fmov	x21, d3
	and	x20, x21, x16
	orr	x16, x18, x16
	orr	x18, x20, x19
	orr	x15, x16, x15
	bic	x13, x13, x18
	and	x14, x15, x14
	and	x15, x13, x16
	orr	x13, x15, x14
	str	x13, [x9, x12]
	orr	x14, x15, x17
	lsl	x13, x8, #6
	str	x14, [x7, x12]
	b.ne	.LBB0_2
// %bb.11:
	ldp	x20, x19, [sp, #16]             // 16-byte Folded Reload
	ldr	x21, [sp], #32                  // 8-byte Folded Reload
.LBB0_12:
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        // -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
