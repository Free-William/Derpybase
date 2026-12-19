	.text
	.file	"k.c"
	.globl	derpish                         // -- Begin function derpish
	.p2align	2
	.type	derpish,@function
derpish:                                // @derpish
// %bb.0:
	stp	x29, x30, [sp, #-96]!           // 16-byte Folded Spill
	stp	x28, x27, [sp, #16]             // 16-byte Folded Spill
	stp	x26, x25, [sp, #32]             // 16-byte Folded Spill
	stp	x24, x23, [sp, #48]             // 16-byte Folded Spill
	stp	x22, x21, [sp, #64]             // 16-byte Folded Spill
	stp	x20, x19, [sp, #80]             // 16-byte Folded Spill
	sub	sp, sp, #2080
	ldr	x8, [sp, #2192]
	stp	x6, x7, [sp, #16]               // 16-byte Folded Spill
	str	x5, [sp, #8]                    // 8-byte Folded Spill
	cmp	x8, #1
	b.lt	.LBB0_19
// %bb.1:
	index	z0.d, #0, #1
	ptrue	p0.s
	cntd	x14
	ptrue	p1.d
	cntw	x15
	movi	v4.4s, #1
	mov	z2.d, x14
	mov	z3.d, x15
	mov	z5.d, #0                        // =0x0
	mov	z6.d, #1                        // =0x1
	mov	z7.s, #1                        // =0x1
	ldr	x5, [sp, #2216]
	mov	z1.d, z0.d
	mov	z16.s, #2                       // =0x2
	ldr	x11, [sp, #2208]
	ldr	x12, [sp, #2184]
	ldr	x13, [sp, #2176]
	mov	x26, xzr
	mov	x9, xzr
	add	x17, sp, #1824
	add	x18, sp, #1568
	incd	z1.d
	add	x19, sp, #1312
	add	x20, sp, #1056
	add	x21, sp, #800
	add	x22, sp, #544
	add	x23, sp, #288
	mov	w24, #1                         // =0x1
	add	x25, sp, #32
.LBB0_2:                                // =>This Loop Header: Depth=1
                                        //     Child Loop BB0_3 Depth 2
                                        //     Child Loop BB0_5 Depth 2
                                        //     Child Loop BB0_7 Depth 2
                                        //     Child Loop BB0_9 Depth 2
                                        //     Child Loop BB0_11 Depth 2
                                        //     Child Loop BB0_13 Depth 2
                                        //     Child Loop BB0_15 Depth 2
                                        //     Child Loop BB0_17 Depth 2
	sub	x16, x8, x26
	mov	x6, #-1                         // =0xffffffffffffffff
	lsl	x29, x9, #3
	lsl	x30, x6, x16
	ldr	x6, [sp, #8]                    // 8-byte Folded Reload
	mov	x10, xzr
	ldr	x7, [x1, x29]
	ldr	x28, [x3, x29]
	ldr	x27, [x6, x29]
	mvn	x30, x30
.LBB0_3:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z17.s }, p0/z, [x0, x10, lsl #2]
	ld1w	{ z18.s }, p0/z, [x2, x10, lsl #2]
	add	z17.s, z18.s, z17.s
	st1w	{ z17.s }, p0, [x17, x10, lsl #2]
	add	x10, x10, x15
	cmp	x10, #64
	b.ne	.LBB0_3
// %bb.4:                               //   in Loop: Header=BB0_2 Depth=1
	cmp	x16, #63
	and	x7, x7, x28
	mov	x10, xzr
	csinv	x16, x30, xzr, le
	and	x28, x7, x16
.LBB0_5:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z17.s }, p0/z, [x17, x10, lsl #2]
	ld1w	{ z18.s }, p0/z, [x4, x10, lsl #2]
	add	z17.s, z18.s, z17.s
	st1w	{ z17.s }, p0, [x18, x10, lsl #2]
	add	x10, x10, x15
	cmp	x10, #64
	b.ne	.LBB0_5
// %bb.6:                               //   in Loop: Header=BB0_2 Depth=1
	mov	x10, xzr
.LBB0_7:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z17.s }, p0/z, [x18, x10, lsl #2]
	smin	z17.s, z17.s, #10
	st1w	{ z17.s }, p0, [x19, x10, lsl #2]
	add	x10, x10, x15
	cmp	x10, #64
	b.ne	.LBB0_7
// %bb.8:                               //   in Loop: Header=BB0_2 Depth=1
	lsl	x16, x26, #2
	ldr	x10, [sp, #16]                  // 8-byte Folded Reload
	mov	x30, xzr
	add	x10, x10, x16
	add	x16, x13, x16
	ldp	q17, q18, [x10]
	ldp	q19, q20, [x10, #32]
	ldp	q21, q22, [x10, #64]
	add	v17.4s, v17.4s, v4.4s
	add	v18.4s, v18.4s, v4.4s
	add	v19.4s, v19.4s, v4.4s
	add	v20.4s, v20.4s, v4.4s
	add	v21.4s, v21.4s, v4.4s
	add	v22.4s, v22.4s, v4.4s
	str	q17, [sp, #1056]
	ldp	q17, q23, [x10, #96]
	str	q18, [sp, #1072]
	str	q19, [sp, #1088]
	ldp	q18, q19, [x10, #128]
	add	v17.4s, v17.4s, v4.4s
	str	q20, [sp, #1104]
	add	v23.4s, v23.4s, v4.4s
	str	q21, [sp, #1120]
	ldp	q20, q21, [x10, #160]
	add	v18.4s, v18.4s, v4.4s
	add	v19.4s, v19.4s, v4.4s
	str	q22, [sp, #1136]
	str	q17, [sp, #1152]
	add	v17.4s, v20.4s, v4.4s
	add	v21.4s, v21.4s, v4.4s
	ldp	q20, q22, [x10, #192]
	str	q23, [sp, #1168]
	str	q18, [sp, #1184]
	str	q19, [sp, #1200]
	add	v18.4s, v20.4s, v4.4s
	add	v20.4s, v22.4s, v4.4s
	str	q21, [sp, #1232]
	ldp	q19, q22, [x10, #224]
	str	q17, [sp, #1216]
	ldp	q23, q21, [x16]
	ldr	x10, [sp, #24]                  // 8-byte Folded Reload
	add	v19.4s, v19.4s, v4.4s
	add	v17.4s, v22.4s, v4.4s
	str	q20, [sp, #1264]
	add	v22.4s, v23.4s, v4.4s
	ldp	q23, q20, [x16, #32]
	str	q18, [sp, #1248]
	add	v18.4s, v21.4s, v4.4s
	add	v21.4s, v23.4s, v4.4s
	str	q19, [sp, #1280]
	ldp	q23, q19, [x16, #64]
	str	q17, [sp, #1296]
	add	v17.4s, v20.4s, v4.4s
	stp	q22, q18, [sp, #800]
	add	v20.4s, v23.4s, v4.4s
	add	v18.4s, v19.4s, v4.4s
	ldp	q23, q19, [x16, #96]
	stp	q21, q17, [sp, #832]
	add	v22.4s, v23.4s, v4.4s
	add	v17.4s, v19.4s, v4.4s
	stp	q20, q18, [sp, #864]
	ldp	q23, q19, [x16, #128]
	add	v21.4s, v23.4s, v4.4s
	add	v18.4s, v19.4s, v4.4s
	stp	q22, q17, [sp, #896]
	ldp	q23, q19, [x16, #160]
	add	v20.4s, v23.4s, v4.4s
	add	v17.4s, v19.4s, v4.4s
	stp	q21, q18, [sp, #928]
	ldp	q23, q19, [x16, #192]
	add	v22.4s, v23.4s, v4.4s
	add	v18.4s, v19.4s, v4.4s
	stp	q20, q17, [sp, #960]
	ldp	q23, q19, [x16, #224]
	ldr	x16, [x10, x29]
	ldr	x29, [x12, x29]
	add	v17.4s, v19.4s, v4.4s
	add	v21.4s, v23.4s, v4.4s
	stp	q22, q18, [sp, #992]
	mov	z18.d, z0.d
	str	q17, [sp, #1040]
	mov	z17.d, z5.d
	str	q21, [sp, #1024]
.LBB0_9:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1sw	{ z19.d }, p1/z, [x19, x30, lsl #2]
	ld1sw	{ z20.d }, p1/z, [x20, x30, lsl #2]
	add	x30, x30, x14
	cmpge	p2.d, p1/z, z19.d, z20.d
	cmp	x30, #64
	mov	z19.d, p2/z, #1                 // =0x1
	lsl	z19.d, p1/m, z19.d, z18.d
	add	z18.d, z18.d, z2.d
	orr	z17.d, z19.d, z17.d
	b.ne	.LBB0_9
// %bb.10:                              //   in Loop: Header=BB0_2 Depth=1
	orv	d17, p1, z17.d
	mov	z18.d, z0.d
	mov	x10, xzr
	fmov	x30, d17
	mov	z17.d, z5.d
.LBB0_11:                               //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1sw	{ z19.d }, p1/z, [x19, x10, lsl #2]
	ld1sw	{ z20.d }, p1/z, [x21, x10, lsl #2]
	add	x10, x10, x14
	cmpge	p2.d, p1/z, z19.d, z20.d
	cmp	x10, #64
	mov	z19.d, p2/z, #1                 // =0x1
	lsl	z19.d, p1/m, z19.d, z18.d
	add	z18.d, z18.d, z2.d
	orr	z17.d, z19.d, z17.d
	b.ne	.LBB0_11
// %bb.12:                              //   in Loop: Header=BB0_2 Depth=1
	orv	d17, p1, z17.d
	and	x10, x28, x27
	mov	z18.d, z0.d
	mov	z19.d, z1.d
	mov	x7, xzr
	fmov	x6, d17
	and	x6, x10, x6
	and	x6, x6, x29
	mov	z17.d, x6
.LBB0_13:                               //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	movprfx	z20, z6
	lsl	z20.d, p1/m, z20.d, z18.d
	movprfx	z21, z6
	lsl	z21.d, p1/m, z21.d, z19.d
	add	z18.d, z18.d, z3.d
	and	z21.d, z21.d, z17.d
	and	z20.d, z20.d, z17.d
	add	z19.d, z19.d, z3.d
	cmpeq	p2.d, p1/z, z20.d, #0
	cmpeq	p3.d, p1/z, z21.d, #0
	mov	z20.d, z7.d
	uzp1	p2.s, p2.s, p3.s
	mov	z20.s, p2/m, #2                 // =0x2
	st1w	{ z20.s }, p0, [x22, x7, lsl #2]
	add	x7, x7, x15
	cmp	x7, #64
	b.ne	.LBB0_13
// %bb.14:                              //   in Loop: Header=BB0_2 Depth=1
	mov	z18.d, z0.d
	mov	z19.d, z1.d
	mov	x7, xzr
.LBB0_15:                               //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	movprfx	z20, z6
	lsl	z20.d, p1/m, z20.d, z18.d
	movprfx	z21, z6
	lsl	z21.d, p1/m, z21.d, z19.d
	add	z18.d, z18.d, z3.d
	and	z21.d, z21.d, z17.d
	and	z20.d, z20.d, z17.d
	add	z19.d, z19.d, z3.d
	cmpeq	p2.d, p1/z, z20.d, #0
	cmpeq	p3.d, p1/z, z21.d, #0
	mov	z20.d, z16.d
	uzp1	p2.s, p2.s, p3.s
	mov	z20.s, p2/m, #3                 // =0x3
	st1w	{ z20.s }, p0, [x23, x7, lsl #2]
	add	x7, x7, x15
	cmp	x7, #64
	b.ne	.LBB0_15
// %bb.16:                              //   in Loop: Header=BB0_2 Depth=1
	and	x6, x30, x10
	mov	x27, xzr
	and	x7, x16, x10
	and	x10, x6, x16
.LBB0_17:                               //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	lsl	x16, x24, x27
	tst	x16, x10
	lsl	x16, x27, #2
	add	x27, x27, #1
	csel	x6, x23, x22, eq
	cmp	x27, #64
	ldr	w6, [x6, x16]
	str	w6, [x25, x16]
	b.ne	.LBB0_17
// %bb.18:                              //   in Loop: Header=BB0_2 Depth=1
	ldp	q17, q18, [sp, #32]
	add	x10, x5, x26, lsl #2
	and	x16, x7, x29
	str	x16, [x11, x9, lsl #3]
	add	x9, x9, #1
	lsl	x26, x9, #6
	add	x0, x0, #256
	add	x2, x2, #256
	stp	q17, q18, [x10]
	ldp	q19, q17, [sp, #64]
	cmp	x26, x8
	add	x4, x4, #256
	stp	q19, q17, [x10, #32]
	ldp	q18, q17, [sp, #96]
	stp	q18, q17, [x10, #64]
	ldp	q19, q17, [sp, #128]
	stp	q19, q17, [x10, #96]
	ldp	q18, q17, [sp, #160]
	stp	q18, q17, [x10, #128]
	ldp	q19, q17, [sp, #192]
	stp	q19, q17, [x10, #160]
	ldp	q18, q17, [sp, #224]
	stp	q18, q17, [x10, #192]
	ldp	q19, q17, [sp, #256]
	stp	q19, q17, [x10, #224]
	b.lt	.LBB0_2
.LBB0_19:
	add	sp, sp, #2080
	ldp	x20, x19, [sp, #80]             // 16-byte Folded Reload
	ldp	x22, x21, [sp, #64]             // 16-byte Folded Reload
	ldp	x24, x23, [sp, #48]             // 16-byte Folded Reload
	ldp	x26, x25, [sp, #32]             // 16-byte Folded Reload
	ldp	x28, x27, [sp, #16]             // 16-byte Folded Reload
	ldp	x29, x30, [sp], #96             // 16-byte Folded Reload
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        // -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
