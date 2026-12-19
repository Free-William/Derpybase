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
	sub	sp, sp, #2112
	ldr	x8, [sp, #2224]
	stp	x5, x7, [sp, #48]               // 16-byte Folded Spill
	stp	x1, x3, [sp, #32]               // 16-byte Folded Spill
	cmp	x8, #1
	b.lt	.LBB0_27
// %bb.1:
	index	z0.d, #0, #1
	ptrue	p0.s
	ldr	x11, [sp, #2248]
	ptrue	p1.d
	ldr	x10, [sp, #2240]
	cntd	x14
	cntw	x15
	mov	z5.d, #0x7fffffff
	movi	v6.4s, #1
	ldr	x13, [sp, #2208]
	mov	z2.d, x14
	mov	z3.d, x15
	mov	z1.d, z0.d
	mov	z4.d, #0                        // =0x0
	mov	z7.d, #1                        // =0x1
	mov	z16.s, #1                       // =0x1
	mov	z17.s, #2                       // =0x2
	stp	x10, x11, [sp, #16]             // 16-byte Folded Spill
	ldr	x10, [sp, #2216]
	mov	x26, xzr
	mov	x9, xzr
	incd	z1.d
	add	x17, sp, #1856
	add	x18, sp, #1600
	add	x19, sp, #1344
	add	x20, sp, #1088
	add	x21, sp, #832
	add	x22, sp, #576
	add	x23, sp, #320
	mov	w24, #1                         // =0x1
	add	x25, sp, #64
	mov	x27, x13
	mov	x28, x6
	str	x10, [sp, #8]                   // 8-byte Folded Spill
.LBB0_2:                                // =>This Loop Header: Depth=1
                                        //     Child Loop BB0_3 Depth 2
                                        //     Child Loop BB0_5 Depth 2
                                        //     Child Loop BB0_7 Depth 2
                                        //     Child Loop BB0_9 Depth 2
                                        //     Child Loop BB0_11 Depth 2
                                        //     Child Loop BB0_13 Depth 2
                                        //     Child Loop BB0_15 Depth 2
                                        //     Child Loop BB0_17 Depth 2
                                        //     Child Loop BB0_19 Depth 2
                                        //     Child Loop BB0_21 Depth 2
                                        //     Child Loop BB0_23 Depth 2
                                        //     Child Loop BB0_25 Depth 2
	lsl	x30, x9, #3
	ldr	x12, [sp, #32]                  // 8-byte Folded Reload
	sub	x29, x8, x26
	mov	x11, #-1                        // =0xffffffffffffffff
	mov	x16, xzr
	mov	x10, xzr
	ldr	x3, [x12, x30]
	ldr	x12, [sp, #40]                  // 8-byte Folded Reload
	lsl	x11, x11, x29
	ldr	x5, [x12, x30]
	ldr	x12, [sp, #48]                  // 8-byte Folded Reload
	mvn	x11, x11
	ldr	x7, [x12, x30]
.LBB0_3:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	lsl	x1, x16, #2
	ldr	w12, [x0, x1]
	ldr	w1, [x2, x1]
	cmn	w12, w1
	cset	w12, vc
	lsl	x12, x12, x16
	add	x16, x16, #1
	cmp	x16, #64
	orr	x10, x12, x10
	b.ne	.LBB0_3
// %bb.4:                               //   in Loop: Header=BB0_2 Depth=1
	cmp	x29, #63
	mov	x16, xzr
	csinv	x29, x11, xzr, le
.LBB0_5:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z18.s }, p0/z, [x0, x16, lsl #2]
	ld1w	{ z19.s }, p0/z, [x2, x16, lsl #2]
	add	z18.s, z19.s, z18.s
	st1w	{ z18.s }, p0, [x17, x16, lsl #2]
	add	x16, x16, x15
	cmp	x16, #64
	b.ne	.LBB0_5
// %bb.6:                               //   in Loop: Header=BB0_2 Depth=1
	mov	x11, xzr
	mov	x16, xzr
.LBB0_7:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	lsl	x12, x11, #2
	ldr	w1, [x17, x12]
	ldr	w12, [x4, x12]
	cmn	w1, w12
	cset	w12, vc
	lsl	x12, x12, x11
	add	x11, x11, #1
	cmp	x11, #64
	orr	x16, x12, x16
	b.ne	.LBB0_7
// %bb.8:                               //   in Loop: Header=BB0_2 Depth=1
	and	x12, x3, x5
	and	x1, x7, x29
	mov	x11, xzr
	and	x12, x12, x1
	and	x7, x12, x10
.LBB0_9:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z18.s }, p0/z, [x17, x11, lsl #2]
	ld1w	{ z19.s }, p0/z, [x4, x11, lsl #2]
	add	z18.s, z19.s, z18.s
	st1w	{ z18.s }, p0, [x18, x11, lsl #2]
	add	x11, x11, x15
	cmp	x11, #64
	b.ne	.LBB0_9
// %bb.10:                              //   in Loop: Header=BB0_2 Depth=1
	mov	x10, xzr
.LBB0_11:                               //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z18.s }, p0/z, [x18, x10, lsl #2]
	smin	z18.s, z18.s, #10
	st1w	{ z18.s }, p0, [x19, x10, lsl #2]
	add	x10, x10, x15
	cmp	x10, #64
	b.ne	.LBB0_11
// %bb.12:                              //   in Loop: Header=BB0_2 Depth=1
	ldr	x10, [sp, #56]                  // 8-byte Folded Reload
	ldr	x12, [sp, #8]                   // 8-byte Folded Reload
	mov	z19.d, z0.d
	mov	z18.d, z4.d
	add	x5, x6, x26, lsl #2
	mov	x11, xzr
	ldr	x10, [x10, x30]
	ldr	x30, [x12, x30]
.LBB0_13:                               //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z20.d }, p1/z, [x28, x11, lsl #2]
	add	x11, x11, x14
	cmpne	p2.d, p1/z, z20.d, z5.d
	cmp	x11, #64
	mov	z20.d, p2/z, #1                 // =0x1
	lsl	z20.d, p1/m, z20.d, z19.d
	add	z19.d, z19.d, z2.d
	orr	z18.d, z20.d, z18.d
	b.ne	.LBB0_13
// %bb.14:                              //   in Loop: Header=BB0_2 Depth=1
	ldp	q19, q20, [x5]
	orv	d18, p1, z18.d
	ldp	q21, q22, [x5, #32]
	and	x16, x7, x16
	ldp	q23, q24, [x5, #64]
	add	x7, x13, x26, lsl #2
	add	v19.4s, v19.4s, v6.4s
	add	v20.4s, v20.4s, v6.4s
	mov	x3, xzr
	add	v21.4s, v21.4s, v6.4s
	add	v22.4s, v22.4s, v6.4s
	add	v23.4s, v23.4s, v6.4s
	add	v24.4s, v24.4s, v6.4s
	str	q19, [sp, #1088]
	ldp	q19, q25, [x5, #96]
	str	q20, [sp, #1104]
	str	q21, [sp, #1120]
	str	q22, [sp, #1136]
	add	v21.4s, v25.4s, v6.4s
	add	v19.4s, v19.4s, v6.4s
	ldp	q20, q22, [x5, #128]
	str	q23, [sp, #1152]
	ldp	q25, q23, [x5, #160]
	str	q24, [sp, #1168]
	add	v20.4s, v20.4s, v6.4s
	str	q21, [sp, #1200]
	add	v22.4s, v22.4s, v6.4s
	add	v24.4s, v25.4s, v6.4s
	ldp	q25, q21, [x5, #192]
	str	q19, [sp, #1184]
	add	v19.4s, v23.4s, v6.4s
	add	v23.4s, v25.4s, v6.4s
	str	q20, [sp, #1216]
	add	v20.4s, v21.4s, v6.4s
	ldp	q25, q21, [x5, #224]
	str	q22, [sp, #1232]
	str	q19, [sp, #1264]
	fmov	x5, d18
	mov	z18.d, z4.d
	str	q24, [sp, #1248]
	add	v19.4s, v21.4s, v6.4s
	add	v22.4s, v25.4s, v6.4s
	str	q23, [sp, #1280]
	str	q20, [sp, #1296]
	str	q19, [sp, #1328]
	mov	z19.d, z0.d
	str	q22, [sp, #1312]
.LBB0_15:                               //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z20.d }, p1/z, [x27, x3, lsl #2]
	add	x3, x3, x14
	cmpne	p2.d, p1/z, z20.d, z5.d
	cmp	x3, #64
	mov	z20.d, p2/z, #1                 // =0x1
	lsl	z20.d, p1/m, z20.d, z19.d
	add	z19.d, z19.d, z2.d
	orr	z18.d, z20.d, z18.d
	b.ne	.LBB0_15
// %bb.16:                              //   in Loop: Header=BB0_2 Depth=1
	ldp	q19, q20, [x7]
	orv	d18, p1, z18.d
	ldp	q21, q22, [x7, #32]
	mov	x3, xzr
	ldp	q23, q24, [x7, #64]
	and	x10, x10, x5
	add	v19.4s, v19.4s, v6.4s
	add	v20.4s, v20.4s, v6.4s
	add	v21.4s, v21.4s, v6.4s
	add	v22.4s, v22.4s, v6.4s
	add	v23.4s, v23.4s, v6.4s
	add	v24.4s, v24.4s, v6.4s
	stp	q19, q20, [sp, #832]
	ldp	q19, q25, [x7, #96]
	stp	q21, q22, [sp, #864]
	ldp	q20, q22, [x7, #128]
	stp	q23, q24, [sp, #896]
	add	v19.4s, v19.4s, v6.4s
	add	v21.4s, v25.4s, v6.4s
	ldp	q25, q23, [x7, #160]
	add	v20.4s, v20.4s, v6.4s
	add	v22.4s, v22.4s, v6.4s
	add	v24.4s, v25.4s, v6.4s
	stp	q19, q21, [sp, #928]
	add	v19.4s, v23.4s, v6.4s
	ldp	q25, q21, [x7, #192]
	stp	q20, q22, [sp, #960]
	add	v23.4s, v25.4s, v6.4s
	add	v20.4s, v21.4s, v6.4s
	stp	q24, q19, [sp, #992]
	ldp	q25, q21, [x7, #224]
	fmov	x7, d18
	mov	z18.d, z4.d
	add	v19.4s, v21.4s, v6.4s
	add	v22.4s, v25.4s, v6.4s
	str	q23, [sp, #1024]
	str	q20, [sp, #1040]
	str	q19, [sp, #1072]
	mov	z19.d, z0.d
	str	q22, [sp, #1056]
.LBB0_17:                               //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1sw	{ z20.d }, p1/z, [x19, x3, lsl #2]
	ld1sw	{ z21.d }, p1/z, [x20, x3, lsl #2]
	add	x3, x3, x14
	cmpge	p2.d, p1/z, z20.d, z21.d
	cmp	x3, #64
	mov	z20.d, p2/z, #1                 // =0x1
	lsl	z20.d, p1/m, z20.d, z19.d
	add	z19.d, z19.d, z2.d
	orr	z18.d, z20.d, z18.d
	b.ne	.LBB0_17
// %bb.18:                              //   in Loop: Header=BB0_2 Depth=1
	orv	d18, p1, z18.d
	mov	z19.d, z0.d
	mov	x11, xzr
	fmov	x3, d18
	mov	z18.d, z4.d
.LBB0_19:                               //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1sw	{ z20.d }, p1/z, [x19, x11, lsl #2]
	ld1sw	{ z21.d }, p1/z, [x21, x11, lsl #2]
	add	x11, x11, x14
	cmpge	p2.d, p1/z, z20.d, z21.d
	cmp	x11, #64
	mov	z20.d, p2/z, #1                 // =0x1
	lsl	z20.d, p1/m, z20.d, z19.d
	add	z19.d, z19.d, z2.d
	orr	z18.d, z20.d, z18.d
	b.ne	.LBB0_19
// %bb.20:                              //   in Loop: Header=BB0_2 Depth=1
	orv	d18, p1, z18.d
	and	x5, x30, x7
	mov	z19.d, z0.d
	mov	z20.d, z1.d
	mov	x11, xzr
	fmov	x12, d18
	and	x12, x16, x12
	and	x12, x12, x5
	mov	z18.d, x12
.LBB0_21:                               //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	movprfx	z21, z7
	lsl	z21.d, p1/m, z21.d, z19.d
	movprfx	z22, z7
	lsl	z22.d, p1/m, z22.d, z20.d
	add	z19.d, z19.d, z3.d
	and	z22.d, z22.d, z18.d
	and	z21.d, z21.d, z18.d
	add	z20.d, z20.d, z3.d
	cmpeq	p2.d, p1/z, z21.d, #0
	cmpeq	p3.d, p1/z, z22.d, #0
	mov	z21.d, z16.d
	uzp1	p2.s, p2.s, p3.s
	mov	z21.s, p2/m, #2                 // =0x2
	st1w	{ z21.s }, p0, [x22, x11, lsl #2]
	add	x11, x11, x15
	cmp	x11, #64
	b.ne	.LBB0_21
// %bb.22:                              //   in Loop: Header=BB0_2 Depth=1
	mov	z19.d, z0.d
	mov	z20.d, z1.d
	mov	x11, xzr
.LBB0_23:                               //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	movprfx	z21, z7
	lsl	z21.d, p1/m, z21.d, z19.d
	movprfx	z22, z7
	lsl	z22.d, p1/m, z22.d, z20.d
	add	z19.d, z19.d, z3.d
	and	z22.d, z22.d, z18.d
	and	z21.d, z21.d, z18.d
	add	z20.d, z20.d, z3.d
	cmpeq	p2.d, p1/z, z21.d, #0
	cmpeq	p3.d, p1/z, z22.d, #0
	mov	z21.d, z17.d
	uzp1	p2.s, p2.s, p3.s
	mov	z21.s, p2/m, #3                 // =0x3
	st1w	{ z21.s }, p0, [x23, x11, lsl #2]
	add	x11, x11, x15
	cmp	x11, #64
	b.ne	.LBB0_23
// %bb.24:                              //   in Loop: Header=BB0_2 Depth=1
	and	x12, x3, x29
	mov	x11, xzr
	and	x12, x12, x10
	and	x3, x12, x16
.LBB0_25:                               //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	lsl	x12, x24, x11
	tst	x12, x3
	lsl	x12, x11, #2
	add	x11, x11, #1
	csel	x1, x23, x22, eq
	cmp	x11, #64
	ldr	w1, [x1, x12]
	str	w1, [x25, x12]
	b.ne	.LBB0_25
// %bb.26:                              //   in Loop: Header=BB0_2 Depth=1
	ldr	x12, [sp, #24]                  // 8-byte Folded Reload
	ldp	q18, q19, [sp, #64]
	and	x11, x5, x16
	add	x2, x2, #256
	add	x0, x0, #256
	add	x16, x12, x26, lsl #2
	and	x10, x11, x10
	ldr	x11, [sp, #16]                  // 8-byte Folded Reload
	add	x4, x4, #256
	add	x28, x28, #256
	add	x27, x27, #256
	stp	q18, q19, [x16]
	ldp	q20, q18, [sp, #96]
	str	x10, [x11, x9, lsl #3]
	add	x9, x9, #1
	lsl	x26, x9, #6
	stp	q20, q18, [x16, #32]
	ldp	q19, q18, [sp, #128]
	cmp	x26, x8
	stp	q19, q18, [x16, #64]
	ldp	q20, q18, [sp, #160]
	stp	q20, q18, [x16, #96]
	ldp	q19, q18, [sp, #192]
	stp	q19, q18, [x16, #128]
	ldp	q20, q18, [sp, #224]
	stp	q20, q18, [x16, #160]
	ldp	q19, q18, [sp, #256]
	stp	q19, q18, [x16, #192]
	ldp	q20, q18, [sp, #288]
	stp	q20, q18, [x16, #224]
	b.lt	.LBB0_2
.LBB0_27:
	add	sp, sp, #2112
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
