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
	sub	sp, sp, #288
	mov	w10, #64108                     // =0xfa6c
	mov	w11, #1427                      // =0x593
	mov	w12, #49084                     // =0xbfbc
	movk	w10, #10, lsl #16
	movk	w11, #65525, lsl #16
	movk	w12, #8, lsl #16
	dup	v0.4s, w10
	mov	w10, #1725                      // =0x6bd
	dup	v1.4s, w11
	movk	w10, #14699, lsl #16
	mov	w11, #1615                      // =0x64f
	dup	v2.4s, w12
	dup	v3.4s, w10
	mov	w10, #50511                     // =0xc54f
	movk	w11, #19571, lsl #16
	movk	w10, #65533, lsl #16
	dup	v5.4s, w11
	mov	w11, #63921                     // =0xf9b1
	dup	v4.4s, w10
	mov	w10, #33275                     // =0x81fb
	movk	w11, #45964, lsl #16
	movk	w10, #58796, lsl #16
	dup	v16.4s, w11
	mov	w11, #32983                     // =0x80d7
	dup	v6.4s, w10
	mov	w10, #32261                     // =0x7e05
	movk	w11, #54827, lsl #16
	movk	w10, #6739, lsl #16
	mov	w12, #43691                     // =0xaaab
	movi	v19.4s, #5
	dup	v7.4s, w10
	mov	w10, #-365                      // =0xfffffe93
	dup	v20.4s, w11
	dup	v17.4s, w10
	mov	w10, #39257                     // =0x9959
	movi	v21.4s, #3
	movk	w10, #1838, lsl #16
	mov	w11, #400                       // =0x190
	movi	v22.4s, #12
	dup	v18.4s, w10
	mov	w10, #306                       // =0x132
	movi	v23.2d, #0xffffffffffffffff
	movk	w12, #10922, lsl #16
	dup	v24.4s, w10
	dup	v25.4s, w11
	dup	v26.4s, w12
	mov	w11, #21846                     // =0x5556
	mov	x9, xzr
	mov	x8, xzr
	mov	x10, #-1                        // =0xffffffffffffffff
	movk	w11, #21845, lsl #16
	mov	x12, sp
	str	d10, [sp, #256]                 // 8-byte Folded Spill
	stp	d9, d8, [sp, #264]              // 16-byte Folded Spill
	str	x29, [sp, #280]                 // 8-byte Folded Spill
.LBB0_2:                                // =>This Loop Header: Depth=1
                                        //     Child Loop BB0_3 Depth 2
	sub	x16, x2, x9
	ldr	x13, [x1, x8, lsl #3]
	mov	x14, xzr
	lsl	x15, x10, x16
	mvn	x15, x15
.LBB0_3:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ldr	q27, [x0, x14]
	add	v28.4s, v27.4s, v0.4s
	add	v29.4s, v27.4s, v2.4s
	cmgt	v27.4s, v27.4s, v1.4s
	bsl	v27.16b, v28.16b, v29.16b
	smull2	v29.2d, v27.4s, v3.4s
	smull	v27.2d, v27.2s, v3.2s
	uzp2	v29.4s, v27.4s, v29.4s
	sshr	v27.4s, v29.4s, #15
	usra	v27.4s, v29.4s, #31
	mla	v28.4s, v27.4s, v4.4s
	smull2	v29.2d, v28.4s, v5.4s
	smull	v30.2d, v28.2s, v5.2s
	smull2	v31.2d, v28.4s, v6.4s
	smull	v8.2d, v28.2s, v6.2s
	smull2	v9.2d, v28.4s, v7.4s
	smull	v10.2d, v28.2s, v7.2s
	uzp2	v29.4s, v30.4s, v29.4s
	uzp2	v30.4s, v8.4s, v31.4s
	uzp2	v31.4s, v10.4s, v9.4s
	sub	v29.4s, v29.4s, v28.4s
	add	v30.4s, v30.4s, v28.4s
	sub	v31.4s, v31.4s, v28.4s
	sshr	v8.4s, v29.4s, #10
	sshr	v9.4s, v30.4s, #15
	sshr	v10.4s, v31.4s, #17
	usra	v8.4s, v29.4s, #31
	usra	v9.4s, v30.4s, #31
	usra	v10.4s, v31.4s, #31
	add	v29.4s, v8.4s, v28.4s
	add	v30.4s, v9.4s, v10.4s
	add	v29.4s, v29.4s, v30.4s
	smull2	v30.2d, v29.4s, v5.4s
	smull	v31.2d, v29.2s, v5.2s
	smull2	v8.2d, v29.4s, v18.4s
	smull	v9.2d, v29.2s, v18.2s
	uzp2	v30.4s, v31.4s, v30.4s
	smull2	v31.2d, v29.4s, v16.4s
	uzp2	v8.4s, v9.4s, v8.4s
	smull	v9.2d, v29.2s, v16.2s
	sub	v30.4s, v30.4s, v29.4s
	uzp2	v31.4s, v9.4s, v31.4s
	sshr	v9.4s, v8.4s, #10
	usra	v9.4s, v8.4s, #31
	add	v29.4s, v31.4s, v29.4s
	sshr	v31.4s, v30.4s, #10
	usra	v31.4s, v30.4s, #31
	sshr	v30.4s, v29.4s, #8
	usra	v30.4s, v29.4s, #31
	add	v28.4s, v28.4s, v9.4s
	movi	v29.4s, #2
	add	v28.4s, v31.4s, v28.4s
	mla	v28.4s, v30.4s, v17.4s
	mla	v30.4s, v27.4s, v25.4s
	mla	v29.4s, v28.4s, v19.4s
	cmgt	v28.4s, v24.4s, v28.4s
	smull2	v31.2d, v29.4s, v20.4s
	smull	v8.2d, v29.2s, v20.2s
	uzp2	v31.4s, v8.4s, v31.4s
	mvn	v8.16b, v28.16b
	and	v28.16b, v28.16b, v21.16b
	bic	v8.4s, #8
	add	v29.4s, v31.4s, v29.4s
	orr	v28.16b, v28.16b, v8.16b
	sshr	v31.4s, v29.4s, #7
	usra	v31.4s, v29.4s, #31
	add	v28.4s, v31.4s, v28.4s
	cmgt	v27.4s, v21.4s, v28.4s
	sub	v27.4s, v30.4s, v27.4s
	mla	v28.4s, v27.4s, v22.4s
	add	v28.4s, v28.4s, v23.4s
	smull2	v27.2d, v28.4s, v26.4s
	smull	v29.2d, v28.2s, v26.2s
	uzp2	v29.4s, v29.4s, v27.4s
	sshr	v27.4s, v29.4s, #1
	usra	v27.4s, v29.4s, #31
	mls	v28.4s, v27.4s, v22.4s
	shl	v27.4s, v27.4s, #2
	xtn	v28.4h, v28.4s
	shl	v28.4h, v28.4h, #8
	sshr	v28.4h, v28.4h, #8
	smov	w17, v28.h[0]
	smov	w18, v28.h[1]
	smov	w3, v28.h[2]
	smull	x17, w17, w11
	smull	x18, w18, w11
	smull	x3, w3, w11
	lsr	x6, x17, #63
	lsr	x17, x17, #32
	lsr	x7, x18, #63
	lsr	x18, x18, #32
	add	w17, w17, w6
	smov	w6, v28.h[3]
	fmov	s28, w17
	add	w18, w18, w7
	lsr	x17, x3, #63
	mov	v28.h[1], w18
	lsr	x18, x3, #32
	smull	x3, w6, w11
	add	w17, w18, w17
	lsr	x18, x3, #32
	mov	v28.h[2], w17
	lsr	x17, x3, #63
	add	w17, w18, w17
	mov	v28.h[3], w17
	ushll	v28.4s, v28.4h, #0
	shl	v28.4s, v28.4s, #24
	ssra	v27.4s, v28.4s, #24
	str	q27, [x12, x14]
	add	x14, x14, #16
	cmp	x14, #256
	b.ne	.LBB0_3
// %bb.4:                               //   in Loop: Header=BB0_2 Depth=1
	ldp	q27, q28, [sp]
	add	x14, x5, x9, lsl #2
	cmp	x16, #63
	add	x0, x0, #256
	csinv	x9, x15, xzr, le
	stp	q27, q28, [x14]
	ldp	q29, q27, [sp, #32]
	and	x9, x13, x9
	str	x9, [x4, x8, lsl #3]
	add	x8, x8, #1
	lsl	x9, x8, #6
	stp	q29, q27, [x14, #32]
	ldp	q28, q27, [sp, #64]
	cmp	x9, x2
	stp	q28, q27, [x14, #64]
	ldp	q29, q27, [sp, #96]
	stp	q29, q27, [x14, #96]
	ldp	q28, q27, [sp, #128]
	stp	q28, q27, [x14, #128]
	ldp	q29, q27, [sp, #160]
	stp	q29, q27, [x14, #160]
	ldp	q28, q27, [sp, #192]
	stp	q28, q27, [x14, #192]
	ldp	q29, q27, [sp, #224]
	stp	q29, q27, [x14, #224]
	b.lt	.LBB0_2
// %bb.5:
	ldp	d9, d8, [sp, #264]              // 16-byte Folded Reload
	ldr	x29, [sp, #280]                 // 8-byte Folded Reload
	ldr	d10, [sp, #256]                 // 8-byte Folded Reload
	add	sp, sp, #288
.LBB0_6:
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        // -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
