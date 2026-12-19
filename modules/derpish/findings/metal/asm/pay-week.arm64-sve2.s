	.text
	.file	"pay-week-k.c"
	.globl	derpish                         // -- Begin function derpish
	.p2align	2
	.type	derpish,@function
derpish:                                // @derpish
// %bb.0:
	cmp	x2, #1
	b.lt	.LBB0_6
// %bb.1:
	sub	sp, sp, #272
	ptrue	p0.s
	mov	w9, #9363                       // =0x2493
	mov	z1.s, #7                        // =0x7
	movk	w9, #37449, lsl #16
	mov	z2.s, #-8                       // =0xfffffffffffffff8
	mov	x11, xzr
	mov	z0.s, w9
	mov	x8, xzr
	mov	x9, #-1                         // =0xffffffffffffffff
	mov	x10, sp
	str	x29, [sp, #256]                 // 8-byte Folded Spill
.LBB0_2:                                // =>This Loop Header: Depth=1
                                        //     Child Loop BB0_3 Depth 2
	sub	x15, x2, x11
	ldr	x12, [x1, x8, lsl #3]
	mov	x13, xzr
	lsl	x14, x9, x15
	mvn	x14, x14
.LBB0_3:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z3.s }, p0/z, [x0, x13, lsl #2]
	mov	z4.d, z3.d
	add	z4.s, z4.s, #3                  // =0x3
	smulh	z5.s, z4.s, z0.s
	add	z5.s, z5.s, z4.s
	asr	z6.s, z5.s, #2
	usra	z6.s, z5.s, #31
	mls	z4.s, p0/m, z6.s, z1.s
	cmphi	p1.s, p0/z, z4.s, z2.s
	add	z4.s, p1/m, z4.s, z1.s
	sub	z3.s, z3.s, z4.s
	st1w	{ z3.s }, p0, [x10, x13, lsl #2]
	incw	x13
	cmp	x13, #64
	b.ne	.LBB0_3
// %bb.4:                               //   in Loop: Header=BB0_2 Depth=1
	ldp	q3, q4, [sp]
	add	x13, x5, x11, lsl #2
	cmp	x15, #63
	add	x0, x0, #256
	csinv	x11, x14, xzr, le
	stp	q3, q4, [x13]
	ldp	q5, q3, [sp, #32]
	and	x11, x12, x11
	str	x11, [x4, x8, lsl #3]
	add	x8, x8, #1
	lsl	x11, x8, #6
	stp	q5, q3, [x13, #32]
	ldp	q4, q3, [sp, #64]
	cmp	x11, x2
	stp	q4, q3, [x13, #64]
	ldp	q5, q3, [sp, #96]
	stp	q5, q3, [x13, #96]
	ldp	q4, q3, [sp, #128]
	stp	q4, q3, [x13, #128]
	ldp	q5, q3, [sp, #160]
	stp	q5, q3, [x13, #160]
	ldp	q4, q3, [sp, #192]
	stp	q4, q3, [x13, #192]
	ldp	q5, q3, [sp, #224]
	stp	q5, q3, [x13, #224]
	b.lt	.LBB0_2
// %bb.5:
	ldr	x29, [sp, #256]                 // 8-byte Folded Reload
	add	sp, sp, #272
.LBB0_6:
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        // -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
