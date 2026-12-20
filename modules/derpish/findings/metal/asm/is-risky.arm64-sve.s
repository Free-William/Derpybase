	.text
	.file	"k.c"
	.globl	derpish                         // -- Begin function derpish
	.p2align	2
	.type	derpish,@function
derpish:                                // @derpish
// %bb.0:
	subs	x10, x2, #1
	b.lt	.LBB0_5
// %bb.1:
	ptrue	p0.d
	index	z0.d, #0, #1
	cntd	x9
	mov	z1.d, x9
	mov	z2.d, #0                        // =0x0
	mov	z3.d, #-1                       // =0xffffffffffffffff
	lsr	x10, x10, #6
	mov	x12, xzr
	mov	x8, xzr
	mov	x11, #-1                        // =0xffffffffffffffff
.LBB0_2:                                // =>This Loop Header: Depth=1
                                        //     Child Loop BB0_3 Depth 2
	sub	x12, x2, x12
	mov	z5.d, z0.d
	mov	z4.d, z2.d
	lsl	x13, x11, x12
	mov	x14, xzr
	mvn	x13, x13
.LBB0_3:                                //   Parent Loop BB0_2 Depth=1
                                        // =>  This Inner Loop Header: Depth=2
	ld1w	{ z6.d }, p0/z, [x0, x14, lsl #2]
	add	x14, x14, x9
	add	z6.d, z6.d, z3.d
	and	z6.d, z6.d, #0xffffffff
	cmplo	p1.d, p0/z, z6.d, #2
	cmp	x14, #64
	mov	z6.d, p1/z, #1                  // =0x1
	lsl	z6.d, p0/m, z6.d, z5.d
	add	z5.d, z5.d, z1.d
	orr	z4.d, z6.d, z4.d
	b.ne	.LBB0_3
// %bb.4:                               //   in Loop: Header=BB0_2 Depth=1
	orv	d4, p0, z4.d
	lsl	x14, x8, #3
	cmp	x12, #63
	csinv	x13, x13, xzr, le
	cmp	x8, x10
	add	x8, x8, #1
	ldr	x12, [x1, x14]
	add	x0, x0, #256
	str	x13, [x4, x14]
	fmov	x15, d4
	and	x15, x12, x15
	lsl	x12, x8, #6
	and	x13, x15, x13
	str	x13, [x3, x14]
	b.ne	.LBB0_2
.LBB0_5:
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        // -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
