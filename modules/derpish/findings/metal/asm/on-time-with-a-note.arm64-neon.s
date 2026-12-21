	.text
	.file	"on-time-with-a-note-k.c"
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
	subs	x9, x6, #1
	b.lt	.LBB0_4
// %bb.1:
	stp	d15, d14, [sp, #-80]!           // 16-byte Folded Spill
	stp	d13, d12, [sp, #16]             // 16-byte Folded Spill
	stp	d11, d10, [sp, #32]             // 16-byte Folded Spill
	stp	d9, d8, [sp, #48]               // 16-byte Folded Spill
	str	x29, [sp, #64]                  // 8-byte Folded Spill
	sub	sp, sp, #768
	adrp	x10, .LCPI0_0
	adrp	x11, .LCPI0_1
	lsr	x9, x9, #6
	ldr	q0, [x10, :lo12:.LCPI0_0]
	adrp	x10, .LCPI0_2
	adrp	x12, .LCPI0_31
	ldr	x8, [sp, #848]
	add	x9, x9, #1
	mov	x13, #-1                        // =0xffffffffffffffff
	str	q0, [sp, #720]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_1]
	adrp	x11, .LCPI0_3
	str	q0, [sp, #704]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_2]
	adrp	x10, .LCPI0_4
	str	q0, [sp, #688]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_3]
	adrp	x11, .LCPI0_6
	str	q0, [sp, #672]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_4]
	adrp	x10, .LCPI0_5
	str	q0, [sp, #656]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_5]
	adrp	x10, .LCPI0_7
	str	q0, [sp, #640]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_6]
	adrp	x11, .LCPI0_9
	str	q0, [sp, #624]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_7]
	adrp	x10, .LCPI0_8
	str	q0, [sp, #608]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_8]
	adrp	x10, .LCPI0_10
	str	q0, [sp, #592]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_9]
	adrp	x11, .LCPI0_12
	str	q0, [sp, #576]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_10]
	adrp	x10, .LCPI0_11
	str	q0, [sp, #560]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_11]
	adrp	x10, .LCPI0_13
	str	q0, [sp, #544]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_12]
	adrp	x11, .LCPI0_15
	str	q0, [sp, #528]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_13]
	adrp	x10, .LCPI0_14
	str	q0, [sp, #752]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_14]
	adrp	x10, .LCPI0_16
	str	q0, [sp, #512]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_15]
	adrp	x11, .LCPI0_18
	str	q0, [sp, #496]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_16]
	adrp	x10, .LCPI0_17
	str	q0, [sp, #480]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_17]
	adrp	x10, .LCPI0_19
	str	q0, [sp, #736]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_18]
	adrp	x11, .LCPI0_21
	str	q0, [sp, #464]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_19]
	adrp	x10, .LCPI0_20
	str	q0, [sp, #448]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_20]
	adrp	x10, .LCPI0_22
	str	q0, [sp, #432]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_21]
	adrp	x11, .LCPI0_24
	str	q0, [sp, #416]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_22]
	adrp	x10, .LCPI0_23
	str	q0, [sp, #400]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_23]
	adrp	x10, .LCPI0_25
	str	q0, [sp, #384]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_24]
	adrp	x11, .LCPI0_27
	str	q0, [sp, #368]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_25]
	adrp	x10, .LCPI0_26
	str	q0, [sp, #352]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_26]
	adrp	x10, .LCPI0_28
	str	q0, [sp, #336]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_27]
	adrp	x11, .LCPI0_30
	str	q0, [sp, #320]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_28]
	adrp	x10, .LCPI0_29
	str	q0, [sp, #48]                   // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_29]
	add	x10, x2, #128
	str	q0, [sp, #32]                   // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_30]
	add	x11, x0, #128
	str	q0, [sp, #16]                   // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_31]
	add	x12, x4, #128
	str	q0, [sp]                        // 16-byte Folded Spill
.LBB0_2:                                // =>This Inner Loop Header: Depth=1
	ldp	q1, q2, [x11, #-128]
	lsl	x15, x13, x6
	ldp	q3, q4, [x10, #-128]
	cmp	x6, #63
	ldp	q16, q17, [x10, #-64]
	csinv	x15, x13, x15, gt
	ldr	q0, [sp, #704]                  // 16-byte Folded Reload
	ldp	q21, q23, [x10, #-32]
	cmgt	v1.4s, v3.4s, v1.4s
	cmgt	v2.4s, v4.4s, v2.4s
	sub	x9, x9, #1
	ldp	q6, q3, [x11, #-96]
	mov	v26.16b, v0.16b
	ldp	q5, q4, [x10, #-96]
	sub	x6, x6, #64
	ushll2	v18.2d, v1.4s, #0
	ushll2	v19.2d, v2.4s, #0
	ushll	v1.2d, v1.2s, #0
	ushll	v2.2d, v2.2s, #0
	ldp	q28, q30, [x12, #-96]
	cmgt	v5.4s, v5.4s, v6.4s
	ldp	q6, q7, [x11, #-64]
	cmgt	v3.4s, v4.4s, v3.4s
	ldr	x17, [x5], #8
	ldr	x18, [x3], #8
	cmgt	v4.4s, v16.4s, v6.4s
	and	v16.16b, v18.16b, v0.16b
	ldr	q0, [sp, #672]                  // 16-byte Folded Reload
	cmgt	v6.4s, v17.4s, v7.4s
	ushll	v7.2d, v5.2s, #0
	ushll	v18.2d, v3.2s, #0
	and	v17.16b, v19.16b, v0.16b
	mov	v31.16b, v0.16b
	ldr	q0, [sp, #720]                  // 16-byte Folded Reload
	ushll	v19.2d, v4.2s, #0
	ushll2	v5.2d, v5.4s, #0
	ushll2	v3.2d, v3.4s, #0
	and	v1.16b, v1.16b, v0.16b
	mov	v27.16b, v0.16b
	ldr	q0, [sp, #688]                  // 16-byte Folded Reload
	ushll	v20.2d, v6.2s, #0
	orr	v16.16b, v17.16b, v16.16b
	ushll2	v4.2d, v4.4s, #0
	and	v2.16b, v2.16b, v0.16b
	mov	v29.16b, v0.16b
	ldr	q0, [sp, #640]                  // 16-byte Folded Reload
	ldp	q22, q17, [x11, #-32]
	ushll2	v6.2d, v6.4s, #0
	and	v7.16b, v7.16b, v0.16b
	mov	v8.16b, v0.16b
	ldr	q0, [sp, #624]                  // 16-byte Folded Reload
	orr	v1.16b, v2.16b, v1.16b
	ldr	x0, [x1], #8
	and	v18.16b, v18.16b, v0.16b
	mov	v9.16b, v0.16b
	ldr	q0, [sp, #576]                  // 16-byte Folded Reload
	cmgt	v21.4s, v21.4s, v22.4s
	and	x2, x17, x15
	and	v19.16b, v19.16b, v0.16b
	mov	v14.16b, v0.16b
	ldr	q0, [sp, #560]                  // 16-byte Folded Reload
	orr	v7.16b, v18.16b, v7.16b
	and	v20.16b, v20.16b, v0.16b
	mov	v15.16b, v0.16b
	ldr	q0, [sp, #656]                  // 16-byte Folded Reload
	and	v2.16b, v5.16b, v0.16b
	mov	v11.16b, v0.16b
	ldr	q0, [sp, #608]                  // 16-byte Folded Reload
	ushll	v5.2d, v21.2s, #0
	orr	v18.16b, v20.16b, v19.16b
	ushll2	v19.2d, v21.4s, #0
	and	v3.16b, v3.16b, v0.16b
	mov	v10.16b, v0.16b
	ldr	q0, [sp, #592]                  // 16-byte Folded Reload
	orr	v1.16b, v7.16b, v1.16b
	ldp	q21, q7, [x11]
	and	v4.16b, v4.16b, v0.16b
	ldr	q0, [sp, #544]                  // 16-byte Folded Reload
	orr	v2.16b, v3.16b, v2.16b
	cmgt	v3.4s, v23.4s, v17.4s
	and	v6.16b, v6.16b, v0.16b
	ldr	q0, [sp, #752]                  // 16-byte Folded Reload
	ldp	q20, q17, [x10]
	and	v5.16b, v5.16b, v0.16b
	ldr	q0, [sp, #528]                  // 16-byte Folded Reload
	orr	v16.16b, v2.16b, v16.16b
	orr	v4.16b, v6.16b, v4.16b
	and	v6.16b, v19.16b, v0.16b
	cmgt	v20.4s, v20.4s, v21.4s
	orr	v5.16b, v5.16b, v18.16b
	ushll2	v18.2d, v3.4s, #0
	ushll	v3.2d, v3.2s, #0
	sshll	v2.2d, v20.2s, #0
	orr	v0.16b, v5.16b, v1.16b
	orr	v1.16b, v6.16b, v4.16b
	cmgt	v4.4s, v17.4s, v7.4s
	sshll2	v6.2d, v20.4s, #0
	ldp	q17, q19, [x11, #32]
	str	q0, [sp, #304]                  // 16-byte Folded Spill
	ldr	q0, [sp, #512]                  // 16-byte Folded Reload
	and	v3.16b, v3.16b, v0.16b
	mov	v13.16b, v0.16b
	ldp	q25, q0, [sp, #480]             // 32-byte Folded Reload
	and	v5.16b, v18.16b, v0.16b
	ldr	q0, [sp, #736]                  // 16-byte Folded Reload
	sshll	v18.2d, v4.2s, #0
	and	v6.16b, v6.16b, v25.16b
	sshll2	v4.2d, v4.4s, #0
	and	v7.16b, v2.16b, v0.16b
	ldp	q2, q20, [x10, #32]
	orr	v5.16b, v6.16b, v5.16b
	cmgt	v0.4s, v2.4s, v17.4s
	ldp	q17, q22, [x10, #64]
	cmgt	v19.4s, v20.4s, v19.4s
	ldp	q21, q20, [x11, #64]
	orr	v3.16b, v7.16b, v3.16b
	str	q0, [sp, #272]                  // 16-byte Folded Spill
	cmgt	v17.4s, v17.4s, v21.4s
	ldp	q21, q2, [sp, #448]             // 32-byte Folded Reload
	sshll2	v6.2d, v19.4s, #0
	cmgt	v20.4s, v22.4s, v20.4s
	ldr	q22, [sp, #416]                 // 16-byte Folded Reload
	and	v7.16b, v18.16b, v2.16b
	sshll	v18.2d, v0.2s, #0
	orr	v0.16b, v1.16b, v16.16b
	and	v4.16b, v4.16b, v21.16b
	sshll2	v16.2d, v17.4s, #0
	sshll	v17.2d, v17.2s, #0
	ldp	q1, q23, [x12, #-128]
	str	q0, [sp, #288]                  // 16-byte Folded Spill
	ldr	q0, [sp, #384]                  // 16-byte Folded Reload
	orr	v3.16b, v7.16b, v3.16b
	and	v7.16b, v18.16b, v22.16b
	sshll	v18.2d, v19.2s, #0
	sshll2	v19.2d, v20.4s, #0
	and	v6.16b, v6.16b, v0.16b
	ldr	q0, [sp, #368]                  // 16-byte Folded Reload
	str	q1, [sp, #80]                   // 16-byte Folded Spill
	str	q23, [sp, #112]                 // 16-byte Folded Spill
	and	v16.16b, v16.16b, v0.16b
	orr	v0.16b, v4.16b, v5.16b
	cmeq	v5.4s, v1.4s, #0
	ldr	q4, [sp, #592]                  // 16-byte Folded Reload
	str	q0, [sp, #240]                  // 16-byte Folded Spill
	orr	v0.16b, v7.16b, v3.16b
	orr	v6.16b, v16.16b, v6.16b
	sshll	v16.2d, v20.2s, #0
	ushll2	v20.2d, v5.4s, #0
	str	q0, [sp, #256]                  // 16-byte Folded Spill
	ldr	q0, [sp, #400]                  // 16-byte Folded Reload
	and	v20.16b, v20.16b, v26.16b
	and	v7.16b, v18.16b, v0.16b
	mov	v3.16b, v0.16b
	ldr	q0, [sp, #352]                  // 16-byte Folded Reload
	cmeq	v18.4s, v23.4s, #0
	ushll	v23.2d, v5.2s, #0
	and	v17.16b, v17.16b, v0.16b
	ldp	q1, q0, [sp, #320]              // 32-byte Folded Reload
	ldp	q5, q26, [x12, #-64]
	ushll2	v24.2d, v18.4s, #0
	ushll	v18.2d, v18.2s, #0
	and	v19.16b, v19.16b, v1.16b
	orr	v7.16b, v17.16b, v7.16b
	and	v16.16b, v16.16b, v0.16b
	cmeq	v17.4s, v28.4s, #0
	and	v18.16b, v18.16b, v29.16b
	and	v24.16b, v24.16b, v31.16b
	cmeq	v29.4s, v5.4s, #0
	orr	v1.16b, v19.16b, v6.16b
	and	v19.16b, v23.16b, v27.16b
	cmeq	v23.4s, v30.4s, #0
	ushll2	v27.2d, v17.4s, #0
	orr	v0.16b, v16.16b, v7.16b
	ushll	v7.2d, v17.2s, #0
	cmeq	v31.4s, v26.4s, #0
	orr	v16.16b, v24.16b, v20.16b
	ushll	v17.2d, v23.2s, #0
	ushll2	v23.2d, v23.4s, #0
	orr	v18.16b, v18.16b, v19.16b
	and	v19.16b, v27.16b, v11.16b
	and	v7.16b, v7.16b, v8.16b
	stp	q0, q1, [sp, #208]              // 32-byte Folded Spill
	ldp	q24, q1, [x12]
	ldr	q0, [sp, #752]                  // 16-byte Folded Reload
	and	v8.16b, v23.16b, v10.16b
	ldp	q27, q23, [x12, #-32]
	and	v17.16b, v17.16b, v9.16b
	ushll	v9.2d, v29.2s, #0
	ushll	v10.2d, v31.2s, #0
	cmeq	v12.4s, v24.4s, #0
	str	q1, [sp, #96]                   // 16-byte Folded Spill
	cmeq	v11.4s, v27.4s, #0
	orr	v19.16b, v8.16b, v19.16b
	orr	v7.16b, v17.16b, v7.16b
	ushll2	v17.2d, v29.4s, #0
	ushll2	v29.2d, v31.4s, #0
	cmeq	v31.4s, v23.4s, #0
	and	v9.16b, v9.16b, v14.16b
	and	v10.16b, v10.16b, v15.16b
	ushll	v14.2d, v11.2s, #0
	sshll	v15.2d, v12.2s, #0
	sshll2	v12.2d, v12.4s, #0
	orr	v18.16b, v7.16b, v18.16b
	ldr	q7, [sp, #544]                  // 16-byte Folded Reload
	and	v20.16b, v17.16b, v4.16b
	orr	v9.16b, v10.16b, v9.16b
	ldp	q6, q17, [x12, #32]
	and	v8.16b, v29.16b, v7.16b
	ushll	v29.2d, v31.2s, #0
	and	v10.16b, v14.16b, v0.16b
	cmeq	v14.4s, v1.4s, #0
	ldr	q0, [sp, #736]                  // 16-byte Folded Reload
	ushll2	v31.2d, v31.4s, #0
	str	q6, [sp, #128]                  // 16-byte Folded Spill
	ushll2	v11.2d, v11.4s, #0
	orr	v16.16b, v19.16b, v16.16b
	and	v1.16b, v29.16b, v13.16b
	and	v15.16b, v15.16b, v0.16b
	cmeq	v0.4s, v6.4s, #0
	sshll	v13.2d, v14.2s, #0
	ldr	q29, [sp, #496]                 // 16-byte Folded Reload
	orr	v9.16b, v10.16b, v9.16b
	and	v10.16b, v12.16b, v25.16b
	orr	v6.16b, v8.16b, v20.16b
	sshll2	v8.2d, v14.4s, #0
	and	v31.16b, v31.16b, v29.16b
	orr	v1.16b, v15.16b, v1.16b
	ldr	q20, [sp, #528]                 // 16-byte Folded Reload
	and	v12.16b, v13.16b, v2.16b
	sshll	v13.2d, v0.2s, #0
	orr	v18.16b, v9.16b, v18.16b
	and	v9.16b, v8.16b, v21.16b
	and	v11.16b, v11.16b, v20.16b
	sshll2	v0.2d, v0.4s, #0
	orr	v19.16b, v10.16b, v31.16b
	ldp	q8, q31, [x12, #64]
	orr	v14.16b, v12.16b, v1.16b
	and	v10.16b, v13.16b, v22.16b
	ldr	q1, [sp, #432]                  // 16-byte Folded Reload
	orr	v21.16b, v11.16b, v6.16b
	cmeq	v11.4s, v17.4s, #0
	str	q17, [sp, #64]                  // 16-byte Folded Spill
	orr	v9.16b, v9.16b, v19.16b
	ldp	q19, q13, [x11, #96]
	orr	v2.16b, v10.16b, v14.16b
	ldp	q10, q14, [x10, #96]
	cmeq	v12.4s, v8.4s, #0
	and	v1.16b, v0.16b, v1.16b
	sshll	v15.2d, v11.2s, #0
	ldr	q17, [sp, #384]                 // 16-byte Folded Reload
	add	x10, x10, #256
	add	x11, x11, #256
	cmgt	v6.4s, v10.4s, v19.4s
	orr	v10.16b, v21.16b, v16.16b
	orr	v2.16b, v2.16b, v18.16b
	sshll	v0.2d, v12.2s, #0
	orr	v1.16b, v1.16b, v9.16b
	sshll2	v9.2d, v11.4s, #0
	ldp	q19, q18, [sp, #352]            // 32-byte Folded Reload
	sshll2	v11.2d, v12.4s, #0
	str	q6, [sp, #144]                  // 16-byte Folded Spill
	cmgt	v6.4s, v14.4s, v13.4s
	and	v9.16b, v9.16b, v17.16b
	stp	q6, q2, [sp, #176]              // 32-byte Folded Spill
	and	v2.16b, v15.16b, v3.16b
	and	v3.16b, v0.16b, v19.16b
	orr	v0.16b, v1.16b, v10.16b
	ldr	q6, [sp, #80]                   // 16-byte Folded Reload
	and	v10.16b, v11.16b, v18.16b
	cmeq	v1.4s, v31.4s, #0
	orr	v3.16b, v3.16b, v2.16b
	str	q0, [sp, #160]                  // 16-byte Folded Spill
	movi	v0.4s, #2
	orr	v9.16b, v10.16b, v9.16b
	cmgt	v21.4s, v0.4s, v6.4s
	ldr	q6, [sp, #112]                  // 16-byte Folded Reload
	cmgt	v2.4s, v0.4s, v28.4s
	cmgt	v28.4s, v0.4s, v30.4s
	sshll2	v30.2d, v1.4s, #0
	sshll	v1.2d, v1.2s, #0
	cmgt	v22.4s, v0.4s, v6.4s
	ldp	q6, q16, [sp, #320]             // 32-byte Folded Reload
	ushll	v11.2d, v21.2s, #0
	ushll2	v21.2d, v21.4s, #0
	ushll2	v13.2d, v2.4s, #0
	ushll2	v14.2d, v28.4s, #0
	ushll	v2.2d, v2.2s, #0
	ushll	v28.2d, v28.2s, #0
	ushll	v10.2d, v22.2s, #0
	ushll2	v12.2d, v22.4s, #0
	and	v1.16b, v1.16b, v16.16b
	ldp	q22, q25, [sp, #704]            // 32-byte Folded Reload
	and	v30.16b, v30.16b, v6.16b
	cmgt	v27.4s, v0.4s, v27.4s
	cmgt	v24.4s, v0.4s, v24.4s
	cmgt	v23.4s, v0.4s, v23.4s
	orr	v3.16b, v1.16b, v3.16b
	cmgt	v1.4s, v0.4s, v5.4s
	ldr	q5, [sp, #32]                   // 16-byte Folded Reload
	and	v11.16b, v11.16b, v25.16b
	and	v15.16b, v21.16b, v22.16b
	orr	v30.16b, v30.16b, v9.16b
	ldp	q21, q25, [sp, #672]            // 32-byte Folded Reload
	cmgt	v31.4s, v0.4s, v31.4s
	and	v12.16b, v12.16b, v21.16b
	ldr	q21, [sp, #656]                 // 16-byte Folded Reload
	and	v10.16b, v10.16b, v25.16b
	cmgt	v25.4s, v0.4s, v26.4s
	and	v13.16b, v13.16b, v21.16b
	ldr	q21, [sp, #608]                 // 16-byte Folded Reload
	orr	v26.16b, v12.16b, v15.16b
	ldr	q15, [sp, #640]                 // 16-byte Folded Reload
	orr	v10.16b, v10.16b, v11.16b
	and	v14.16b, v14.16b, v21.16b
	ldp	q22, q21, [x12, #96]
	and	v2.16b, v2.16b, v15.16b
	ldr	q15, [sp, #624]                 // 16-byte Folded Reload
	add	x12, x12, #256
	cmeq	v9.4s, v22.4s, #0
	orr	v11.16b, v14.16b, v13.16b
	ushll	v13.2d, v1.2s, #0
	and	v28.16b, v28.16b, v15.16b
	ldr	q15, [sp, #576]                 // 16-byte Folded Reload
	ushll	v14.2d, v25.2s, #0
	ushll2	v1.2d, v1.4s, #0
	ushll2	v25.2d, v25.4s, #0
	cmgt	v22.4s, v0.4s, v22.4s
	sshll	v12.2d, v9.2s, #0
	and	v13.16b, v13.16b, v15.16b
	ldr	q15, [sp, #560]                 // 16-byte Folded Reload
	sshll2	v9.2d, v9.4s, #0
	orr	v2.16b, v28.16b, v2.16b
	orr	v26.16b, v11.16b, v26.16b
	and	v14.16b, v14.16b, v15.16b
	ushll	v15.2d, v27.2s, #0
	and	v1.16b, v1.16b, v4.16b
	and	v25.16b, v25.16b, v7.16b
	ushll2	v27.2d, v27.4s, #0
	ldr	q4, [sp, #48]                   // 16-byte Folded Reload
	and	v12.16b, v12.16b, v5.16b
	ldr	q7, [sp, #752]                  // 16-byte Folded Reload
	orr	v2.16b, v2.16b, v10.16b
	and	v9.16b, v9.16b, v4.16b
	orr	v28.16b, v14.16b, v13.16b
	and	v13.16b, v15.16b, v7.16b
	orr	v25.16b, v25.16b, v1.16b
	and	v27.16b, v27.16b, v20.16b
	orr	v12.16b, v12.16b, v3.16b
	ldr	q3, [sp, #96]                   // 16-byte Folded Reload
	orr	v1.16b, v9.16b, v30.16b
	sshll2	v9.2d, v24.4s, #0
	ushll2	v30.2d, v23.4s, #0
	orr	v28.16b, v13.16b, v28.16b
	orr	v25.16b, v27.16b, v25.16b
	cmgt	v27.4s, v0.4s, v3.4s
	ldr	q3, [sp, #480]                  // 16-byte Folded Reload
	ushll	v23.2d, v23.2s, #0
	sshll	v24.2d, v24.2s, #0
	and	v30.16b, v30.16b, v29.16b
	and	v9.16b, v9.16b, v3.16b
	ldr	q3, [sp, #512]                  // 16-byte Folded Reload
	orr	v20.16b, v28.16b, v2.16b
	ldr	q2, [sp, #64]                   // 16-byte Folded Reload
	cmgt	v28.4s, v0.4s, v8.4s
	orr	v25.16b, v25.16b, v26.16b
	and	v23.16b, v23.16b, v3.16b
	ldr	q3, [sp, #736]                  // 16-byte Folded Reload
	sshll2	v26.2d, v27.4s, #0
	cmgt	v2.4s, v0.4s, v2.4s
	sshll	v27.2d, v27.2s, #0
	orr	v29.16b, v9.16b, v30.16b
	and	v24.16b, v24.16b, v3.16b
	ldp	q7, q3, [sp, #448]              // 32-byte Folded Reload
	sshll2	v8.2d, v28.4s, #0
	sshll	v28.2d, v28.2s, #0
	sshll2	v30.2d, v2.4s, #0
	sshll	v2.2d, v2.2s, #0
	orr	v23.16b, v24.16b, v23.16b
	and	v24.16b, v27.16b, v3.16b
	ldr	q3, [sp, #128]                  // 16-byte Folded Reload
	and	v26.16b, v26.16b, v7.16b
	and	v28.16b, v28.16b, v19.16b
	cmgt	v7.4s, v0.4s, v3.4s
	and	v27.16b, v30.16b, v17.16b
	and	v30.16b, v8.16b, v18.16b
	sshll2	v8.2d, v31.4s, #0
	ldr	q3, [sp, #400]                  // 16-byte Folded Reload
	orr	v23.16b, v24.16b, v23.16b
	sshll	v24.2d, v31.2s, #0
	orr	v26.16b, v26.16b, v29.16b
	cmeq	v31.4s, v21.4s, #0
	and	v2.16b, v2.16b, v3.16b
	sshll	v29.2d, v7.2s, #0
	orr	v27.16b, v30.16b, v27.16b
	and	v30.16b, v8.16b, v6.16b
	sshll2	v7.2d, v7.4s, #0
	cmgt	v21.4s, v0.4s, v21.4s
	ldp	q3, q6, [sp, #416]              // 32-byte Folded Reload
	and	v24.16b, v24.16b, v16.16b
	orr	v2.16b, v28.16b, v2.16b
	sshll	v28.2d, v22.2s, #0
	sshll2	v22.2d, v22.4s, #0
	orr	v27.16b, v30.16b, v27.16b
	sshll2	v30.2d, v31.4s, #0
	sshll	v31.2d, v31.2s, #0
	and	v7.16b, v7.16b, v6.16b
	and	v29.16b, v29.16b, v3.16b
	ldr	q3, [sp, #16]                   // 16-byte Folded Reload
	orr	v2.16b, v24.16b, v2.16b
	and	v22.16b, v22.16b, v4.16b
	and	v24.16b, v28.16b, v5.16b
	ldr	q0, [sp, #272]                  // 16-byte Folded Reload
	ldr	q16, [sp, #144]                 // 16-byte Folded Reload
	sshll2	v28.2d, v21.4s, #0
	orr	v7.16b, v7.16b, v26.16b
	and	v26.16b, v31.16b, v3.16b
	ldr	q31, [sp]                       // 16-byte Folded Reload
	orr	v23.16b, v29.16b, v23.16b
	orr	v2.16b, v24.16b, v2.16b
	sshll2	v24.2d, v0.4s, #0
	and	v29.16b, v30.16b, v31.16b
	orr	v22.16b, v22.16b, v27.16b
	sshll	v27.2d, v16.2s, #0
	sshll2	v19.2d, v16.4s, #0
	sshll	v21.2d, v21.2s, #0
	orr	v0.16b, v26.16b, v12.16b
	orr	v20.16b, v23.16b, v20.16b
	and	v23.16b, v24.16b, v6.16b
	and	v28.16b, v28.16b, v31.16b
	orr	v1.16b, v29.16b, v1.16b
	and	v24.16b, v27.16b, v5.16b
	orr	v7.16b, v7.16b, v25.16b
	and	v19.16b, v19.16b, v4.16b
	ldp	q5, q4, [sp, #160]              // 32-byte Folded Reload
	and	v21.16b, v21.16b, v3.16b
	orr	v22.16b, v28.16b, v22.16b
	orr	v1.16b, v1.16b, v5.16b
	ldp	q6, q5, [sp, #192]              // 32-byte Folded Reload
	sshll	v16.2d, v4.2s, #0
	orr	v2.16b, v21.16b, v2.16b
	sshll2	v21.2d, v4.4s, #0
	orr	v7.16b, v22.16b, v7.16b
	orr	v0.16b, v0.16b, v6.16b
	orr	v6.16b, v24.16b, v5.16b
	ldp	q5, q4, [sp, #224]              // 32-byte Folded Reload
	and	v16.16b, v16.16b, v3.16b
	ldr	q3, [sp, #256]                  // 16-byte Folded Reload
	orr	v4.16b, v23.16b, v4.16b
	orr	v5.16b, v19.16b, v5.16b
	and	v17.16b, v21.16b, v31.16b
	orr	v2.16b, v2.16b, v20.16b
	orr	v0.16b, v0.16b, v1.16b
	ldr	q1, [sp, #304]                  // 16-byte Folded Reload
	orr	v1.16b, v3.16b, v1.16b
	ldr	q3, [sp, #288]                  // 16-byte Folded Reload
	orr	v2.16b, v2.16b, v7.16b
	orr	v3.16b, v4.16b, v3.16b
	orr	v4.16b, v17.16b, v5.16b
	orr	v5.16b, v16.16b, v6.16b
	ext	v6.16b, v0.16b, v0.16b, #8
	ext	v7.16b, v2.16b, v2.16b, #8
	orr	v3.16b, v4.16b, v3.16b
	orr	v1.16b, v5.16b, v1.16b
	orr	v0.8b, v0.8b, v6.8b
	orr	v2.8b, v2.8b, v7.8b
	orr	v1.16b, v1.16b, v3.16b
	fmov	x14, d0
	fmov	x16, d2
	ext	v0.16b, v1.16b, v1.16b, #8
	bic	x14, x14, x17
	and	x16, x16, x2
	and	x17, x0, x18
	orr	x16, x16, x14
	and	x18, x17, x15
	orr	x14, x14, x2
	orr	v0.8b, v1.8b, v0.8b
	and	x16, x16, x15
	orr	x2, x16, x18
	eor	x15, x16, x15
	and	x16, x2, x14
	and	x14, x17, x14
	fmov	x0, d0
	and	x18, x18, x0
	bic	x15, x15, x18
	orr	x16, x16, x18
	and	x14, x14, x15
	str	x16, [x8], #8
	str	x14, [x7], #8
	cbnz	x9, .LBB0_2
// %bb.3:
	add	sp, sp, #768
	ldp	d9, d8, [sp, #48]               // 16-byte Folded Reload
	ldr	x29, [sp, #64]                  // 8-byte Folded Reload
	ldp	d11, d10, [sp, #32]             // 16-byte Folded Reload
	ldp	d13, d12, [sp, #16]             // 16-byte Folded Reload
	ldp	d15, d14, [sp], #80             // 16-byte Folded Reload
.LBB0_4:
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        // -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
