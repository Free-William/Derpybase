	.text
	.file	"no-note-k.c"
	.globl	derpish                         // -- Begin function derpish
	.p2align	2
	.type	derpish,@function
derpish:                                // @derpish
// %bb.0:
	subs	x9, x2, #1
	b.lt	.LBB0_5
// %bb.1:
	ptrue	p0.d
	index	z0.d, #0, #1
	cntd	x10
	mov	z1.d, x10
	mov	z2.d, #0                        // =0x0
	lsr	x9, x9, #6
	mov	x11, xzr
	mov	x8, xzr
	mov	x10, #-1                        // =0xffffffffffffffff
.LBB0_2:                                // =>This Loop Header: Depth=1
                                        //     Child Loop BB0_3 Depth 2
	sub	x14, x2, x11
	mov	z4.d, z0.d
	mov	z3.d, z2.d
	lsl	x12, x10, x14
	ldr	x11, [x1, x8, lsl #3]
	mov	x13, xzr
	mvn	x12, x12
.LBB0_3:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1sw	{ z5.d }, p0/z, [x0, x13, lsl #2]
	incd	x13
	cmplt	p1.d, p0/z, z5.d, #2
	cmp	x13, #64
	mov	z5.d, p1/z, #1                  // =0x1
	lsl	z5.d, p0/m, z5.d, z4.d
	add	z4.d, z4.d, z1.d
	orr	z3.d, z5.d, z3.d
	b.ne	.LBB0_3
// %bb.4:                               //   in Loop: Header=BB0_2 Depth=1
	orv	d3, p0, z3.d
	cmp	x14, #63
	lsl	x13, x8, #3
	csinv	x12, x12, xzr, le
	cmp	x8, x9
	add	x8, x8, #1
	and	x11, x11, x12
	add	x0, x0, #256
	str	x12, [x4, x13]
	eor	x15, x11, x12
	fmov	x14, d3
	and	x14, x14, x11
	lsl	x11, x8, #6
	orr	x12, x14, x15
	str	x12, [x3, x13]
	b.ne	.LBB0_2
.LBB0_5:
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        // -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
