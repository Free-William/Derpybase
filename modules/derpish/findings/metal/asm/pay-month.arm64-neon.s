	.text
	.file	"pay-month-k.c"
	.globl	derpish                         // -- Begin function derpish
	.p2align	2
	.type	derpish,@function
derpish:                                // @derpish
// %bb.0:
	cmp	x2, #1
	b.lt	.LBB0_6
// %bb.1:
	sub	sp, sp, #272
	mov	w9, #64108                      // =0xfa6c
	mov	w10, #49084                     // =0xbfbc
	movi	v18.4s, #5
	movk	w9, #10, lsl #16
	movk	w10, #8, lsl #16
	movi	v19.4s, #3
	dup	v0.4s, w9
	mov	w9, #1725                       // =0x6bd
	dup	v1.4s, w10
	movk	w9, #14699, lsl #16
	mov	w10, #50511                     // =0xc54f
	mov	w12, #400                       // =0x190
	dup	v2.4s, w9
	mov	w9, #1615                       // =0x64f
	movk	w10, #65533, lsl #16
	movk	w9, #19571, lsl #16
	dup	v3.4s, w10
	mov	w10, #32261                     // =0x7e05
	dup	v4.4s, w9
	mov	w9, #33275                      // =0x81fb
	movk	w10, #6739, lsl #16
	movk	w9, #58796, lsl #16
	dup	v6.4s, w10
	mov	w10, #39257                     // =0x9959
	dup	v5.4s, w9
	mov	w9, #63921                      // =0xf9b1
	movk	w10, #1838, lsl #16
	movk	w9, #45964, lsl #16
	dup	v17.4s, w10
	mov	w10, #306                       // =0x132
	dup	v7.4s, w9
	mov	w9, #-365                       // =0xfffffe93
	movi	v20.4s, #12
	dup	v16.4s, w9
	mov	w9, #32983                      // =0x80d7
	movi	v21.2d, #0xffffffffffffffff
	movk	w9, #54827, lsl #16
	dup	v23.4s, w10
	dup	v24.4s, w12
	dup	v22.4s, w9
	mov	x11, xzr
	mov	x8, xzr
	mov	x9, #-1                         // =0xffffffffffffffff
	mov	x10, sp
	str	d8, [sp, #256]                  // 8-byte Folded Spill
	str	x29, [sp, #264]                 // 8-byte Folded Spill
.LBB0_2:                                // =>This Loop Header: Depth=1
                                        //     Child Loop BB0_3 Depth 2
	sub	x15, x2, x11
	ldr	x12, [x1, x8, lsl #3]
	mov	x13, xzr
	lsl	x14, x9, x15
	mvn	x14, x14
.LBB0_3:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ldr	q25, [x0, x13]
	add	v26.4s, v25.4s, v0.4s
	add	v25.4s, v25.4s, v1.4s
	cmlt	v27.4s, v26.4s, #0
	bif	v25.16b, v26.16b, v27.16b
	smull2	v27.2d, v25.4s, v2.4s
	smull	v25.2d, v25.2s, v2.2s
	uzp2	v27.4s, v25.4s, v27.4s
	sshr	v25.4s, v27.4s, #15
	usra	v25.4s, v27.4s, #31
	mla	v26.4s, v25.4s, v3.4s
	smull2	v27.2d, v26.4s, v4.4s
	smull	v28.2d, v26.2s, v4.2s
	smull2	v29.2d, v26.4s, v5.4s
	smull	v30.2d, v26.2s, v5.2s
	smull2	v31.2d, v26.4s, v6.4s
	smull	v8.2d, v26.2s, v6.2s
	uzp2	v27.4s, v28.4s, v27.4s
	uzp2	v28.4s, v30.4s, v29.4s
	uzp2	v29.4s, v8.4s, v31.4s
	sub	v27.4s, v27.4s, v26.4s
	add	v28.4s, v28.4s, v26.4s
	sub	v29.4s, v29.4s, v26.4s
	sshr	v30.4s, v27.4s, #10
	sshr	v31.4s, v28.4s, #15
	sshr	v8.4s, v29.4s, #17
	usra	v30.4s, v27.4s, #31
	usra	v31.4s, v28.4s, #31
	usra	v8.4s, v29.4s, #31
	add	v27.4s, v30.4s, v26.4s
	add	v28.4s, v31.4s, v8.4s
	add	v27.4s, v27.4s, v28.4s
	smull2	v28.2d, v27.4s, v4.4s
	smull	v29.2d, v27.2s, v4.2s
	smull2	v30.2d, v27.4s, v17.4s
	smull	v31.2d, v27.2s, v17.2s
	uzp2	v28.4s, v29.4s, v28.4s
	smull2	v29.2d, v27.4s, v7.4s
	uzp2	v30.4s, v31.4s, v30.4s
	smull	v31.2d, v27.2s, v7.2s
	sub	v28.4s, v28.4s, v27.4s
	uzp2	v29.4s, v31.4s, v29.4s
	sshr	v31.4s, v30.4s, #10
	usra	v31.4s, v30.4s, #31
	add	v27.4s, v29.4s, v27.4s
	sshr	v29.4s, v28.4s, #10
	usra	v29.4s, v28.4s, #31
	sshr	v28.4s, v27.4s, #8
	usra	v28.4s, v27.4s, #31
	add	v26.4s, v26.4s, v31.4s
	movi	v27.4s, #2
	add	v26.4s, v29.4s, v26.4s
	mla	v26.4s, v28.4s, v16.4s
	mla	v28.4s, v25.4s, v24.4s
	mla	v27.4s, v26.4s, v18.4s
	cmgt	v26.4s, v23.4s, v26.4s
	smull2	v29.2d, v27.4s, v22.4s
	smull	v30.2d, v27.2s, v22.2s
	uzp2	v29.4s, v30.4s, v29.4s
	mvn	v30.16b, v26.16b
	and	v26.16b, v26.16b, v19.16b
	bic	v30.4s, #8
	add	v27.4s, v29.4s, v27.4s
	orr	v26.16b, v26.16b, v30.16b
	sshr	v29.4s, v27.4s, #7
	usra	v29.4s, v27.4s, #31
	add	v26.4s, v29.4s, v26.4s
	cmgt	v25.4s, v19.4s, v26.4s
	sub	v25.4s, v28.4s, v25.4s
	mla	v26.4s, v25.4s, v20.4s
	add	v25.4s, v26.4s, v21.4s
	str	q25, [x10, x13]
	add	x13, x13, #16
	cmp	x13, #256
	b.ne	.LBB0_3
// %bb.4:                               //   in Loop: Header=BB0_2 Depth=1
	ldp	q25, q26, [sp]
	add	x13, x5, x11, lsl #2
	cmp	x15, #63
	add	x0, x0, #256
	csinv	x11, x14, xzr, le
	stp	q25, q26, [x13]
	ldp	q27, q25, [sp, #32]
	and	x11, x12, x11
	str	x11, [x4, x8, lsl #3]
	add	x8, x8, #1
	lsl	x11, x8, #6
	stp	q27, q25, [x13, #32]
	ldp	q26, q25, [sp, #64]
	cmp	x11, x2
	stp	q26, q25, [x13, #64]
	ldp	q27, q25, [sp, #96]
	stp	q27, q25, [x13, #96]
	ldp	q26, q25, [sp, #128]
	stp	q26, q25, [x13, #128]
	ldp	q27, q25, [sp, #160]
	stp	q27, q25, [x13, #160]
	ldp	q26, q25, [sp, #192]
	stp	q26, q25, [x13, #192]
	ldp	q27, q25, [sp, #224]
	stp	q27, q25, [x13, #224]
	b.lt	.LBB0_2
// %bb.5:
	ldr	x29, [sp, #264]                 // 8-byte Folded Reload
	ldr	d8, [sp, #256]                  // 8-byte Folded Reload
	add	sp, sp, #272
.LBB0_6:
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        // -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
