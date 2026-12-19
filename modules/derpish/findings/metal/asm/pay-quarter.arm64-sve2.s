	.text
	.file	"pay-quarter-k.c"
	.globl	derpish                         // -- Begin function derpish
	.p2align	2
	.type	derpish,@function
derpish:                                // @derpish
// %bb.0:
	cmp	x2, #1
	b.lt	.LBB0_6
// %bb.1:
	sub	sp, sp, #304
	mov	w9, #64108                      // =0xfa6c
	mov	w10, #49084                     // =0xbfbc
	ptrue	p0.s
	movk	w9, #10, lsl #16
	movk	w10, #8, lsl #16
	mov	z18.s, #5                       // =0x5
	mov	z0.s, w9
	mov	w9, #1725                       // =0x6bd
	mov	z1.s, w10
	movk	w9, #14699, lsl #16
	mov	w10, #33275                     // =0x81fb
	mov	z19.s, #2                       // =0x2
	mov	z2.s, w9
	mov	w9, #50511                      // =0xc54f
	movk	w10, #58796, lsl #16
	movk	w9, #65533, lsl #16
	mov	z5.s, w10
	mov	w10, #-365                      // =0xfffffe93
	mov	z3.s, w9
	mov	w9, #1615                       // =0x64f
	mov	z16.s, w10
	movk	w9, #19571, lsl #16
	mov	z22.s, #-9                      // =0xfffffffffffffff7
	mov	z24.s, #1                       // =0x1
	mov	z4.s, w9
	mov	w9, #32261                      // =0x7e05
	mov	z25.s, #12                      // =0xc
	movk	w9, #6739, lsl #16
	mov	z26.s, #-1                      // =0xffffffffffffffff
	mov	x11, xzr
	mov	z6.s, w9
	mov	w9, #63921                      // =0xf9b1
	mov	x8, xzr
	movk	w9, #45964, lsl #16
	mov	x10, sp
	stp	d11, d10, [sp, #256]            // 16-byte Folded Spill
	mov	z7.s, w9
	mov	w9, #39257                      // =0x9959
	stp	d9, d8, [sp, #272]              // 16-byte Folded Spill
	movk	w9, #1838, lsl #16
	str	x29, [sp, #288]                 // 8-byte Folded Spill
	mov	z17.s, w9
	mov	w9, #32983                      // =0x80d7
	movk	w9, #54827, lsl #16
	mov	z20.s, w9
	mov	w9, #306                        // =0x132
	mov	z21.s, w9
	mov	w9, #400                        // =0x190
	mov	z23.s, w9
	mov	w9, #21846                      // =0x5556
	movk	w9, #21845, lsl #16
	mov	z27.s, w9
	mov	x9, #-1                         // =0xffffffffffffffff
.LBB0_2:                                // =>This Loop Header: Depth=1
                                        //     Child Loop BB0_3 Depth 2
	sub	x15, x2, x11
	ldr	x12, [x1, x8, lsl #3]
	mov	x13, xzr
	lsl	x14, x9, x15
	mvn	x14, x14
.LBB0_3:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z28.s }, p0/z, [x0, x13, lsl #2]
	add	z29.s, z28.s, z0.s
	add	z28.s, z28.s, z1.s
	cmplt	p1.s, p0/z, z29.s, #0
	sel	z28.s, p1, z28.s, z29.s
	smulh	z28.s, z28.s, z2.s
	asr	z30.s, z28.s, #15
	usra	z30.s, z28.s, #31
	movprfx	z28, z29
	mla	z28.s, p0/m, z30.s, z3.s
	smulh	z29.s, z28.s, z4.s
	smulh	z31.s, z28.s, z5.s
	smulh	z8.s, z28.s, z6.s
	sub	z29.s, z29.s, z28.s
	add	z31.s, z31.s, z28.s
	sub	z8.s, z8.s, z28.s
	asr	z9.s, z29.s, #10
	asr	z10.s, z31.s, #15
	asr	z11.s, z8.s, #17
	usra	z9.s, z29.s, #31
	usra	z10.s, z31.s, #31
	usra	z11.s, z8.s, #31
	add	z29.s, z9.s, z28.s
	add	z31.s, z10.s, z11.s
	add	z29.s, z29.s, z31.s
	smulh	z31.s, z29.s, z4.s
	smulh	z8.s, z29.s, z17.s
	smulh	z9.s, z29.s, z7.s
	sub	z31.s, z31.s, z29.s
	asr	z10.s, z8.s, #10
	add	z29.s, z9.s, z29.s
	usra	z10.s, z8.s, #31
	asr	z8.s, z31.s, #10
	usra	z8.s, z31.s, #31
	asr	z31.s, z29.s, #8
	add	z28.s, z28.s, z10.s
	usra	z31.s, z29.s, #31
	add	z28.s, z8.s, z28.s
	mla	z28.s, p0/m, z31.s, z16.s
	movprfx	z29, z19
	mla	z29.s, p0/m, z28.s, z18.s
	smulh	z8.s, z29.s, z20.s
	add	z29.s, z8.s, z29.s
	cmpgt	p1.s, p0/z, z21.s, z28.s
	mov	z28.d, z22.d
	asr	z8.s, z29.s, #7
	mov	z28.s, p1/m, #3                 // =0x3
	usra	z8.s, z29.s, #31
	movprfx	z29, z31
	mla	z29.s, p0/m, z30.s, z23.s
	add	z28.s, z8.s, z28.s
	cmplt	p1.s, p0/z, z28.s, #3
	add	z29.s, p1/m, z29.s, z24.s
	mla	z28.s, p0/m, z29.s, z25.s
	add	z28.s, z28.s, z26.s
	movprfx	z29, z28
	sdiv	z29.s, p0/m, z29.s, z25.s
	mls	z28.s, p0/m, z29.s, z25.s
	sxtb	z28.s, p0/m, z28.s
	smulh	z28.s, z28.s, z27.s
	usra	z28.s, z28.s, #31
	sxtb	z28.s, p0/m, z28.s
	adr	z28.s, [z28.s, z29.s, lsl #2]
	st1w	{ z28.s }, p0, [x10, x13, lsl #2]
	incw	x13
	cmp	x13, #64
	b.ne	.LBB0_3
// %bb.4:                               //   in Loop: Header=BB0_2 Depth=1
	ldp	q28, q29, [sp]
	add	x13, x5, x11, lsl #2
	cmp	x15, #63
	add	x0, x0, #256
	csinv	x11, x14, xzr, le
	stp	q28, q29, [x13]
	ldp	q30, q28, [sp, #32]
	and	x11, x12, x11
	str	x11, [x4, x8, lsl #3]
	add	x8, x8, #1
	lsl	x11, x8, #6
	stp	q30, q28, [x13, #32]
	ldp	q29, q28, [sp, #64]
	cmp	x11, x2
	stp	q29, q28, [x13, #64]
	ldp	q30, q28, [sp, #96]
	stp	q30, q28, [x13, #96]
	ldp	q29, q28, [sp, #128]
	stp	q29, q28, [x13, #128]
	ldp	q30, q28, [sp, #160]
	stp	q30, q28, [x13, #160]
	ldp	q29, q28, [sp, #192]
	stp	q29, q28, [x13, #192]
	ldp	q30, q28, [sp, #224]
	stp	q30, q28, [x13, #224]
	b.lt	.LBB0_2
// %bb.5:
	ldp	d9, d8, [sp, #272]              // 16-byte Folded Reload
	ldr	x29, [sp, #288]                 // 8-byte Folded Reload
	ldp	d11, d10, [sp, #256]            // 16-byte Folded Reload
	add	sp, sp, #304
.LBB0_6:
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        // -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
