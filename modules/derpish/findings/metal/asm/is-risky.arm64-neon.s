	.text
	.file	"is-risky-k.c"
	.section	.rodata.cst16,"aM",@progbits,16
	.p2align	4, 0x0                          // -- Begin function derpish
.LCPI0_0:
	.xword	1                               // 0x1
	.xword	2                               // 0x2
.LCPI0_1:
	.xword	4                               // 0x4
	.xword	8                               // 0x8
.LCPI0_2:
	.xword	16                              // 0x10
	.xword	32                              // 0x20
.LCPI0_3:
	.xword	64                              // 0x40
	.xword	128                             // 0x80
.LCPI0_4:
	.xword	1024                            // 0x400
	.xword	2048                            // 0x800
.LCPI0_5:
	.xword	256                             // 0x100
	.xword	512                             // 0x200
.LCPI0_6:
	.xword	4096                            // 0x1000
	.xword	8192                            // 0x2000
.LCPI0_7:
	.xword	16384                           // 0x4000
	.xword	32768                           // 0x8000
.LCPI0_8:
	.xword	262144                          // 0x40000
	.xword	524288                          // 0x80000
.LCPI0_9:
	.xword	65536                           // 0x10000
	.xword	131072                          // 0x20000
.LCPI0_10:
	.xword	1048576                         // 0x100000
	.xword	2097152                         // 0x200000
.LCPI0_11:
	.xword	4194304                         // 0x400000
	.xword	8388608                         // 0x800000
.LCPI0_12:
	.xword	67108864                        // 0x4000000
	.xword	134217728                       // 0x8000000
.LCPI0_13:
	.xword	16777216                        // 0x1000000
	.xword	33554432                        // 0x2000000
.LCPI0_14:
	.xword	268435456                       // 0x10000000
	.xword	536870912                       // 0x20000000
.LCPI0_15:
	.xword	1073741824                      // 0x40000000
	.xword	2147483648                      // 0x80000000
.LCPI0_16:
	.xword	17179869184                     // 0x400000000
	.xword	34359738368                     // 0x800000000
.LCPI0_17:
	.xword	4294967296                      // 0x100000000
	.xword	8589934592                      // 0x200000000
.LCPI0_18:
	.xword	68719476736                     // 0x1000000000
	.xword	137438953472                    // 0x2000000000
.LCPI0_19:
	.xword	274877906944                    // 0x4000000000
	.xword	549755813888                    // 0x8000000000
.LCPI0_20:
	.xword	4398046511104                   // 0x40000000000
	.xword	8796093022208                   // 0x80000000000
.LCPI0_21:
	.xword	1099511627776                   // 0x10000000000
	.xword	2199023255552                   // 0x20000000000
.LCPI0_22:
	.xword	17592186044416                  // 0x100000000000
	.xword	35184372088832                  // 0x200000000000
.LCPI0_23:
	.xword	70368744177664                  // 0x400000000000
	.xword	140737488355328                 // 0x800000000000
.LCPI0_24:
	.xword	1125899906842624                // 0x4000000000000
	.xword	2251799813685248                // 0x8000000000000
.LCPI0_25:
	.xword	281474976710656                 // 0x1000000000000
	.xword	562949953421312                 // 0x2000000000000
.LCPI0_26:
	.xword	4503599627370496                // 0x10000000000000
	.xword	9007199254740992                // 0x20000000000000
.LCPI0_27:
	.xword	18014398509481984               // 0x40000000000000
	.xword	36028797018963968               // 0x80000000000000
.LCPI0_28:
	.xword	288230376151711744              // 0x400000000000000
	.xword	576460752303423488              // 0x800000000000000
.LCPI0_29:
	.xword	72057594037927936               // 0x100000000000000
	.xword	144115188075855872              // 0x200000000000000
.LCPI0_30:
	.xword	1152921504606846976             // 0x1000000000000000
	.xword	2305843009213693952             // 0x2000000000000000
.LCPI0_31:
	.xword	4611686018427387904             // 0x4000000000000000
	.xword	-9223372036854775808            // 0x8000000000000000
	.text
	.globl	derpish
	.p2align	2
	.type	derpish,@function
derpish:                                // @derpish
// %bb.0:
	subs	x8, x2, #1
	b.lt	.LBB0_4
// %bb.1:
	sub	sp, sp, #368
	adrp	x9, .LCPI0_0
	adrp	x10, .LCPI0_1
	adrp	x11, .LCPI0_4
	ldr	q1, [x9, :lo12:.LCPI0_0]
	adrp	x9, .LCPI0_2
	stp	d11, d10, [sp, #320]            // 16-byte Folded Spill
	stp	d9, d8, [sp, #336]              // 16-byte Folded Spill
	movi	v0.4s, #2
	lsr	x8, x8, #6
	str	q1, [sp, #272]                  // 16-byte Folded Spill
	ldr	q1, [x10, :lo12:.LCPI0_1]
	adrp	x10, .LCPI0_3
	stp	d13, d12, [sp, #304]            // 16-byte Folded Spill
	add	x8, x8, #1
	str	q1, [sp, #256]                  // 16-byte Folded Spill
	ldr	q1, [x9, :lo12:.LCPI0_2]
	adrp	x9, .LCPI0_5
	stp	d15, d14, [sp, #288]            // 16-byte Folded Spill
	str	q1, [sp, #240]                  // 16-byte Folded Spill
	ldr	q1, [x10, :lo12:.LCPI0_3]
	adrp	x10, .LCPI0_6
	str	x29, [sp, #352]                 // 8-byte Folded Spill
	str	q1, [sp, #224]                  // 16-byte Folded Spill
	ldr	q1, [x11, :lo12:.LCPI0_4]
	adrp	x11, .LCPI0_7
	str	q1, [sp, #208]                  // 16-byte Folded Spill
	ldr	q1, [x9, :lo12:.LCPI0_5]
	adrp	x9, .LCPI0_8
	str	q1, [sp, #192]                  // 16-byte Folded Spill
	ldr	q1, [x10, :lo12:.LCPI0_6]
	adrp	x10, .LCPI0_9
	str	q1, [sp, #176]                  // 16-byte Folded Spill
	ldr	q1, [x11, :lo12:.LCPI0_7]
	adrp	x11, .LCPI0_10
	str	q1, [sp, #160]                  // 16-byte Folded Spill
	ldr	q1, [x9, :lo12:.LCPI0_8]
	adrp	x9, .LCPI0_11
	str	q1, [sp, #144]                  // 16-byte Folded Spill
	ldr	q1, [x10, :lo12:.LCPI0_9]
	adrp	x10, .LCPI0_12
	str	q1, [sp, #128]                  // 16-byte Folded Spill
	ldr	q1, [x11, :lo12:.LCPI0_10]
	adrp	x11, .LCPI0_13
	str	q1, [sp, #112]                  // 16-byte Folded Spill
	ldr	q1, [x9, :lo12:.LCPI0_11]
	adrp	x9, .LCPI0_14
	str	q1, [sp, #96]                   // 16-byte Folded Spill
	ldr	q1, [x10, :lo12:.LCPI0_12]
	adrp	x10, .LCPI0_15
	str	q1, [sp, #80]                   // 16-byte Folded Spill
	ldr	q1, [x11, :lo12:.LCPI0_13]
	adrp	x11, .LCPI0_16
	str	q1, [sp, #64]                   // 16-byte Folded Spill
	ldr	q1, [x9, :lo12:.LCPI0_14]
	adrp	x9, .LCPI0_17
	str	q1, [sp, #48]                   // 16-byte Folded Spill
	ldr	q1, [x10, :lo12:.LCPI0_15]
	adrp	x10, .LCPI0_18
	ldr	q27, [x10, :lo12:.LCPI0_18]
	adrp	x10, .LCPI0_21
	str	q1, [sp, #32]                   // 16-byte Folded Spill
	ldr	q1, [x11, :lo12:.LCPI0_16]
	adrp	x11, .LCPI0_19
	ldr	q28, [x11, :lo12:.LCPI0_19]
	adrp	x11, .LCPI0_22
	ldr	q30, [x10, :lo12:.LCPI0_21]
	str	q1, [sp, #16]                   // 16-byte Folded Spill
	ldr	q1, [x9, :lo12:.LCPI0_17]
	adrp	x9, .LCPI0_20
	ldr	q29, [x9, :lo12:.LCPI0_20]
	ldr	q31, [x11, :lo12:.LCPI0_22]
	adrp	x9, .LCPI0_23
	adrp	x10, .LCPI0_24
	adrp	x11, .LCPI0_25
	ldr	q8, [x9, :lo12:.LCPI0_23]
	ldr	q9, [x10, :lo12:.LCPI0_24]
	ldr	q10, [x11, :lo12:.LCPI0_25]
	adrp	x9, .LCPI0_26
	adrp	x10, .LCPI0_27
	adrp	x11, .LCPI0_28
	ldr	q11, [x9, :lo12:.LCPI0_26]
	ldr	q12, [x10, :lo12:.LCPI0_27]
	ldr	q13, [x11, :lo12:.LCPI0_28]
	adrp	x9, .LCPI0_29
	adrp	x10, .LCPI0_30
	adrp	x11, .LCPI0_31
	str	q1, [sp]                        // 16-byte Folded Spill
	ldr	q14, [x9, :lo12:.LCPI0_29]
	ldr	q15, [x10, :lo12:.LCPI0_30]
	ldr	q1, [x11, :lo12:.LCPI0_31]
	add	x9, x0, #128
	mov	x10, #-1                        // =0xffffffffffffffff
.LBB0_2:                                // =>This Inner Loop Header: Depth=1
	ldp	q2, q3, [x9, #-128]
	lsl	x11, x10, x2
	ldp	q4, q5, [x9, #-96]
	cmp	x2, #63
	ldp	q22, q23, [sp, #256]            // 32-byte Folded Reload
	csinv	x11, x10, x11, gt
	bic	v2.4s, #1
	bic	v3.4s, #1
	sub	x8, x8, #1
	bic	v4.4s, #1
	bic	v5.4s, #1
	sub	x2, x2, #64
	ldp	q6, q7, [x9, #-64]
	cmeq	v2.4s, v2.4s, v0.4s
	cmeq	v3.4s, v3.4s, v0.4s
	cmeq	v4.4s, v4.4s, v0.4s
	cmeq	v5.4s, v5.4s, v0.4s
	bic	v6.4s, #1
	bic	v7.4s, #1
	ushll	v18.2d, v2.2s, #0
	ushll2	v2.2d, v2.4s, #0
	ushll2	v19.2d, v3.4s, #0
	ushll	v3.2d, v3.2s, #0
	ushll	v20.2d, v4.2s, #0
	ushll2	v21.2d, v5.4s, #0
	ushll	v5.2d, v5.2s, #0
	ushll2	v4.2d, v4.4s, #0
	cmeq	v6.4s, v6.4s, v0.4s
	and	v18.16b, v18.16b, v23.16b
	and	v2.16b, v2.16b, v22.16b
	cmeq	v7.4s, v7.4s, v0.4s
	ldp	q22, q23, [sp, #224]            // 32-byte Folded Reload
	ldp	q16, q17, [x9, #-32]
	ldr	x12, [x1], #8
	and	v3.16b, v3.16b, v23.16b
	and	v19.16b, v19.16b, v22.16b
	ldp	q22, q23, [sp, #192]            // 32-byte Folded Reload
	bic	v16.4s, #1
	bic	v17.4s, #1
	str	x11, [x4], #8
	orr	v3.16b, v3.16b, v18.16b
	orr	v2.16b, v19.16b, v2.16b
	ushll	v19.2d, v6.2s, #0
	and	v20.16b, v20.16b, v22.16b
	ldr	q22, [sp, #176]                 // 16-byte Folded Reload
	and	v4.16b, v4.16b, v23.16b
	ushll2	v6.2d, v6.4s, #0
	ushll2	v23.2d, v7.4s, #0
	ushll	v7.2d, v7.2s, #0
	and	v22.16b, v5.16b, v22.16b
	ldr	q5, [sp, #160]                  // 16-byte Folded Reload
	cmeq	v16.4s, v16.4s, v0.4s
	cmeq	v17.4s, v17.4s, v0.4s
	and	v18.16b, v21.16b, v5.16b
	ldp	q21, q5, [x9]
	orr	v4.16b, v18.16b, v4.16b
	orr	v18.16b, v22.16b, v20.16b
	bic	v21.4s, #1
	ldp	q20, q22, [sp, #128]            // 32-byte Folded Reload
	bic	v5.4s, #1
	orr	v2.16b, v4.16b, v2.16b
	ldp	q4, q25, [sp, #64]              // 32-byte Folded Reload
	and	v6.16b, v6.16b, v22.16b
	and	v19.16b, v19.16b, v20.16b
	cmeq	v21.4s, v21.4s, v0.4s
	ldp	q20, q22, [sp, #96]             // 32-byte Folded Reload
	orr	v3.16b, v18.16b, v3.16b
	and	v7.16b, v7.16b, v22.16b
	ushll	v22.2d, v16.2s, #0
	ushll2	v16.2d, v16.4s, #0
	and	v20.16b, v23.16b, v20.16b
	ldp	q23, q24, [x9, #64]
	orr	v7.16b, v7.16b, v19.16b
	ushll	v19.2d, v17.2s, #0
	and	v16.16b, v16.16b, v25.16b
	ldr	q25, [sp, #48]                  // 16-byte Folded Reload
	orr	v6.16b, v20.16b, v6.16b
	sshll	v20.2d, v21.2s, #0
	and	v18.16b, v22.16b, v4.16b
	ldp	q4, q22, [x9, #32]
	and	v19.16b, v19.16b, v25.16b
	ldr	q25, [sp]                       // 16-byte Folded Reload
	sshll2	v21.2d, v21.4s, #0
	ushll2	v17.2d, v17.4s, #0
	bic	v23.4s, #1
	orr	v6.16b, v16.16b, v6.16b
	and	v20.16b, v20.16b, v25.16b
	ldp	q25, q26, [sp, #16]             // 32-byte Folded Reload
	bic	v22.4s, #1
	bic	v24.4s, #1
	bic	v4.4s, #1
	orr	v2.16b, v6.16b, v2.16b
	and	v21.16b, v21.16b, v25.16b
	cmeq	v25.4s, v5.4s, v0.4s
	and	v17.16b, v17.16b, v26.16b
	orr	v5.16b, v18.16b, v7.16b
	cmeq	v7.4s, v22.4s, v0.4s
	cmeq	v18.4s, v23.4s, v0.4s
	orr	v16.16b, v20.16b, v19.16b
	cmeq	v24.4s, v24.4s, v0.4s
	cmeq	v4.4s, v4.4s, v0.4s
	sshll2	v19.2d, v25.4s, #0
	sshll	v20.2d, v25.2s, #0
	orr	v17.16b, v21.16b, v17.16b
	ldp	q23, q25, [x9, #96]
	sshll2	v21.2d, v7.4s, #0
	sshll2	v22.2d, v18.4s, #0
	sshll	v7.2d, v7.2s, #0
	sshll	v18.2d, v18.2s, #0
	sshll2	v26.2d, v24.4s, #0
	sshll	v24.2d, v24.2s, #0
	and	v19.16b, v19.16b, v28.16b
	bic	v23.4s, #1
	and	v21.16b, v21.16b, v8.16b
	bic	v25.4s, #1
	and	v22.16b, v22.16b, v9.16b
	and	v7.16b, v7.16b, v31.16b
	and	v18.16b, v18.16b, v10.16b
	and	v20.16b, v20.16b, v27.16b
	and	v26.16b, v26.16b, v12.16b
	orr	v17.16b, v19.16b, v17.16b
	cmeq	v23.4s, v23.4s, v0.4s
	orr	v3.16b, v5.16b, v3.16b
	add	x9, x9, #256
	orr	v21.16b, v22.16b, v21.16b
	sshll	v22.2d, v4.2s, #0
	sshll2	v4.2d, v4.4s, #0
	orr	v7.16b, v18.16b, v7.16b
	and	v18.16b, v24.16b, v11.16b
	orr	v16.16b, v20.16b, v16.16b
	sshll	v24.2d, v23.2s, #0
	sshll2	v19.2d, v23.4s, #0
	cmeq	v23.4s, v25.4s, v0.4s
	orr	v20.16b, v26.16b, v21.16b
	and	v4.16b, v4.16b, v29.16b
	and	v21.16b, v22.16b, v30.16b
	orr	v7.16b, v18.16b, v7.16b
	and	v18.16b, v24.16b, v14.16b
	and	v19.16b, v19.16b, v13.16b
	sshll2	v22.2d, v23.4s, #0
	sshll	v23.2d, v23.2s, #0
	orr	v5.16b, v21.16b, v16.16b
	orr	v4.16b, v4.16b, v17.16b
	orr	v6.16b, v18.16b, v7.16b
	orr	v7.16b, v19.16b, v20.16b
	and	v17.16b, v22.16b, v1.16b
	and	v16.16b, v23.16b, v15.16b
	orr	v3.16b, v5.16b, v3.16b
	orr	v2.16b, v4.16b, v2.16b
	orr	v4.16b, v17.16b, v7.16b
	orr	v5.16b, v16.16b, v6.16b
	orr	v2.16b, v4.16b, v2.16b
	orr	v3.16b, v5.16b, v3.16b
	orr	v2.16b, v3.16b, v2.16b
	ext	v3.16b, v2.16b, v2.16b, #8
	orr	v2.8b, v2.8b, v3.8b
	fmov	x13, d2
	and	x12, x12, x13
	and	x12, x12, x11
	str	x12, [x3], #8
	cbnz	x8, .LBB0_2
// %bb.3:
	ldp	d9, d8, [sp, #336]              // 16-byte Folded Reload
	ldr	x29, [sp, #352]                 // 8-byte Folded Reload
	ldp	d11, d10, [sp, #320]            // 16-byte Folded Reload
	ldp	d13, d12, [sp, #304]            // 16-byte Folded Reload
	ldp	d15, d14, [sp, #288]            // 16-byte Folded Reload
	add	sp, sp, #368
.LBB0_4:
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        // -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
