	.text
	.file	"no-note-k.c"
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
	stp	d15, d14, [sp, #-80]!           // 16-byte Folded Spill
	stp	d13, d12, [sp, #16]             // 16-byte Folded Spill
	stp	d11, d10, [sp, #32]             // 16-byte Folded Spill
	stp	d9, d8, [sp, #48]               // 16-byte Folded Spill
	str	x29, [sp, #64]                  // 8-byte Folded Spill
	sub	sp, sp, #736
	adrp	x9, .LCPI0_0
	adrp	x10, .LCPI0_1
	adrp	x11, .LCPI0_2
	ldr	q0, [x9, :lo12:.LCPI0_0]
	adrp	x9, .LCPI0_3
	movi	v13.4s, #2
	lsr	x8, x8, #6
	str	q0, [sp, #720]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_1]
	adrp	x10, .LCPI0_4
	add	x8, x8, #1
	str	q0, [sp, #272]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_2]
	adrp	x11, .LCPI0_31
	str	q0, [sp, #704]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_3]
	adrp	x9, .LCPI0_5
	str	q0, [sp, #688]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_4]
	adrp	x10, .LCPI0_7
	str	q0, [sp, #256]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_5]
	adrp	x9, .LCPI0_6
	str	q0, [sp, #672]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_6]
	adrp	x9, .LCPI0_8
	str	q0, [sp, #656]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_7]
	adrp	x10, .LCPI0_10
	str	q0, [sp, #240]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_8]
	adrp	x9, .LCPI0_9
	str	q0, [sp, #640]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_9]
	adrp	x9, .LCPI0_11
	str	q0, [sp, #224]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_10]
	adrp	x10, .LCPI0_13
	str	q0, [sp, #624]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_11]
	adrp	x9, .LCPI0_12
	str	q0, [sp, #608]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_12]
	adrp	x9, .LCPI0_14
	str	q0, [sp, #592]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_13]
	adrp	x10, .LCPI0_16
	str	q0, [sp, #208]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_14]
	adrp	x9, .LCPI0_15
	str	q0, [sp, #576]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_15]
	adrp	x9, .LCPI0_17
	str	q0, [sp, #192]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_16]
	adrp	x10, .LCPI0_19
	str	q0, [sp, #176]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_17]
	adrp	x9, .LCPI0_18
	str	q0, [sp, #160]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_18]
	adrp	x9, .LCPI0_20
	str	q0, [sp, #560]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_19]
	adrp	x10, .LCPI0_22
	str	q0, [sp, #144]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_20]
	adrp	x9, .LCPI0_21
	ldr	q17, [sp, #144]                 // 16-byte Folded Reload
	str	q0, [sp, #544]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_21]
	adrp	x9, .LCPI0_23
	str	q0, [sp, #128]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_22]
	adrp	x10, .LCPI0_25
	str	q0, [sp, #112]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_23]
	adrp	x9, .LCPI0_24
	str	q0, [sp, #96]                   // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_24]
	adrp	x9, .LCPI0_26
	str	q0, [sp, #80]                   // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_25]
	adrp	x10, .LCPI0_28
	str	q0, [sp, #528]                  // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_26]
	adrp	x9, .LCPI0_27
	str	q0, [sp, #64]                   // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_27]
	adrp	x9, .LCPI0_29
	str	q0, [sp, #48]                   // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_28]
	adrp	x10, .LCPI0_30
	str	q0, [sp, #32]                   // 16-byte Folded Spill
	ldr	q0, [x9, :lo12:.LCPI0_29]
	add	x9, x0, #128
	str	q0, [sp, #512]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_30]
	mov	x10, #-1                        // =0xffffffffffffffff
	str	q0, [sp, #16]                   // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_31]
	str	q0, [sp]                        // 16-byte Folded Spill
.LBB0_2:                                // =>This Inner Loop Header: Depth=1
	ldp	q1, q0, [x9, #-128]
	lsl	x11, x10, x2
	ldr	q16, [x9, #32]
	cmp	x2, #63
	sub	x8, x8, #1
	ldr	x12, [x1], #8
	csinv	x11, x10, x11, gt
	str	q0, [sp, #464]                  // 16-byte Folded Spill
	cmeq	v2.4s, v0.4s, #0
	cmeq	v11.4s, v16.4s, #0
	ldp	q0, q4, [x9, #-96]
	stp	q0, q1, [sp, #400]              // 32-byte Folded Spill
	cmeq	v1.4s, v1.4s, #0
	str	q16, [sp, #320]                 // 16-byte Folded Spill
	and	x15, x12, x11
	ushll	v19.2d, v2.2s, #0
	ushll2	v2.2d, v2.4s, #0
	sub	x2, x2, #64
	cmeq	v3.4s, v0.4s, #0
	cmeq	v20.4s, v4.4s, #0
	ldp	q0, q5, [x9, #-64]
	ushll2	v18.2d, v1.4s, #0
	ushll	v1.2d, v1.2s, #0
	ushll	v23.2d, v3.2s, #0
	ushll2	v24.2d, v3.4s, #0
	ushll2	v26.2d, v20.4s, #0
	stp	q0, q5, [sp, #432]              // 32-byte Folded Spill
	cmeq	v21.4s, v0.4s, #0
	cmeq	v22.4s, v5.4s, #0
	ldp	q0, q3, [sp, #704]              // 32-byte Folded Reload
	ldr	q5, [sp, #272]                  // 16-byte Folded Reload
	ushll	v20.2d, v20.2s, #0
	and	v25.16b, v18.16b, v5.16b
	ushll	v27.2d, v21.2s, #0
	ushll2	v21.2d, v21.4s, #0
	and	v19.16b, v19.16b, v0.16b
	ldr	q0, [sp, #688]                  // 16-byte Folded Reload
	and	v1.16b, v1.16b, v3.16b
	ldp	q3, q18, [sp, #240]             // 32-byte Folded Reload
	ushll2	v28.2d, v22.4s, #0
	and	v2.16b, v2.16b, v0.16b
	ldp	q0, q6, [x9, #-32]
	orr	v1.16b, v19.16b, v1.16b
	ushll	v22.2d, v22.2s, #0
	and	v24.16b, v24.16b, v18.16b
	stp	q0, q6, [sp, #368]              // 32-byte Folded Spill
	cmeq	v19.4s, v0.4s, #0
	orr	v2.16b, v2.16b, v25.16b
	ldp	q0, q7, [sp, #656]              // 32-byte Folded Reload
	and	v25.16b, v26.16b, v3.16b
	cmeq	v30.4s, v6.4s, #0
	ushll	v29.2d, v19.2s, #0
	ushll2	v19.2d, v19.4s, #0
	and	v20.16b, v20.16b, v0.16b
	ldr	q0, [sp, #640]                  // 16-byte Folded Reload
	and	v23.16b, v23.16b, v7.16b
	orr	v24.16b, v25.16b, v24.16b
	and	v26.16b, v21.16b, v0.16b
	ldp	q7, q0, [sp, #608]              // 32-byte Folded Reload
	orr	v23.16b, v20.16b, v23.16b
	ldp	q20, q21, [sp, #208]            // 32-byte Folded Reload
	orr	v2.16b, v24.16b, v2.16b
	and	v28.16b, v28.16b, v7.16b
	and	v22.16b, v22.16b, v0.16b
	and	v27.16b, v27.16b, v21.16b
	ldp	q0, q6, [x9]
	orr	v1.16b, v23.16b, v1.16b
	ushll2	v23.2d, v30.4s, #0
	orr	v25.16b, v28.16b, v26.16b
	orr	v22.16b, v22.16b, v27.16b
	and	v27.16b, v29.16b, v20.16b
	stp	q0, q6, [sp, #336]              // 32-byte Folded Spill
	cmeq	v26.4s, v0.4s, #0
	ushll	v28.2d, v30.2s, #0
	ldp	q0, q7, [sp, #576]              // 32-byte Folded Reload
	cmeq	v30.4s, v6.4s, #0
	orr	v22.16b, v27.16b, v22.16b
	sshll	v29.2d, v26.2s, #0
	sshll2	v26.2d, v26.4s, #0
	and	v19.16b, v19.16b, v7.16b
	and	v28.16b, v28.16b, v0.16b
	sshll2	v10.2d, v30.4s, #0
	orr	v0.16b, v22.16b, v1.16b
	ldp	q7, q6, [sp, #176]              // 32-byte Folded Reload
	sshll	v30.2d, v30.2s, #0
	orr	v27.16b, v19.16b, v25.16b
	ldp	q24, q25, [x9, #48]
	ldr	q19, [sp, #160]                 // 16-byte Folded Reload
	str	q0, [sp, #496]                  // 16-byte Folded Spill
	and	v31.16b, v23.16b, v6.16b
	and	v26.16b, v26.16b, v7.16b
	ldr	q23, [x9, #80]
	and	v29.16b, v29.16b, v19.16b
	cmeq	v9.4s, v25.4s, #0
	orr	v0.16b, v27.16b, v2.16b
	cmeq	v8.4s, v24.4s, #0
	ldp	q1, q2, [sp, #528]              // 32-byte Folded Reload
	cmgt	v24.4s, v13.4s, v24.4s
	cmgt	v25.4s, v13.4s, v25.4s
	orr	v27.16b, v29.16b, v28.16b
	sshll	v29.2d, v9.2s, #0
	str	q0, [sp, #480]                  // 16-byte Folded Spill
	ldr	q0, [sp, #560]                  // 16-byte Folded Reload
	orr	v28.16b, v26.16b, v31.16b
	sshll	v22.2d, v8.2s, #0
	and	v31.16b, v10.16b, v17.16b
	cmeq	v10.4s, v23.4s, #0
	sshll2	v8.2d, v8.4s, #0
	and	v30.16b, v30.16b, v0.16b
	and	v29.16b, v29.16b, v1.16b
	ldp	q0, q1, [x9, #96]
	sshll2	v9.2d, v9.4s, #0
	ldr	q26, [sp, #112]                 // 16-byte Folded Reload
	cmeq	v15.4s, v0.4s, #0
	sshll	v14.2d, v10.2s, #0
	sshll2	v10.2d, v10.4s, #0
	stp	q0, q1, [sp, #288]              // 32-byte Folded Spill
	ldp	q1, q0, [sp, #80]               // 32-byte Folded Reload
	and	v12.16b, v22.16b, v26.16b
	ldp	q16, q22, [sp, #48]             // 32-byte Folded Reload
	orr	v28.16b, v31.16b, v28.16b
	sshll	v31.2d, v11.2s, #0
	sshll2	v11.2d, v11.4s, #0
	and	v8.16b, v8.16b, v0.16b
	and	v9.16b, v9.16b, v1.16b
	orr	v27.16b, v30.16b, v27.16b
	orr	v29.16b, v29.16b, v12.16b
	and	v12.16b, v14.16b, v22.16b
	sshll	v14.2d, v15.2s, #0
	and	v30.16b, v11.16b, v2.16b
	ldr	q2, [sp, #512]                  // 16-byte Folded Reload
	cmgt	v23.4s, v13.4s, v23.4s
	orr	v8.16b, v9.16b, v8.16b
	and	v9.16b, v10.16b, v16.16b
	sshll2	v10.2d, v15.4s, #0
	ldr	q15, [sp, #128]                 // 16-byte Folded Reload
	and	v11.16b, v14.16b, v2.16b
	ldr	q2, [sp, #416]                  // 16-byte Folded Reload
	orr	v29.16b, v12.16b, v29.16b
	add	x9, x9, #256
	and	v31.16b, v31.16b, v15.16b
	cmgt	v12.4s, v13.4s, v2.4s
	ldr	q2, [sp, #32]                   // 16-byte Folded Reload
	orr	v8.16b, v9.16b, v8.16b
	and	v9.16b, v10.16b, v2.16b
	ldr	q10, [sp, #464]                 // 16-byte Folded Reload
	orr	v27.16b, v31.16b, v27.16b
	cmgt	v31.4s, v13.4s, v4.4s
	orr	v4.16b, v30.16b, v28.16b
	cmgt	v10.4s, v13.4s, v10.4s
	ushll2	v28.2d, v12.4s, #0
	orr	v14.16b, v9.16b, v8.16b
	str	q27, [sp, #464]                 // 16-byte Folded Spill
	ldr	q27, [sp, #400]                 // 16-byte Folded Reload
	ushll2	v9.2d, v31.4s, #0
	str	q4, [sp, #400]                  // 16-byte Folded Spill
	orr	v4.16b, v11.16b, v29.16b
	ushll	v29.2d, v12.2s, #0
	cmgt	v27.4s, v13.4s, v27.4s
	ushll2	v30.2d, v10.4s, #0
	ushll	v10.2d, v10.2s, #0
	and	v9.16b, v9.16b, v3.16b
	ldr	q3, [sp, #720]                  // 16-byte Folded Reload
	and	v28.16b, v28.16b, v5.16b
	str	q4, [sp, #416]                  // 16-byte Folded Spill
	ldp	q4, q5, [sp, #432]              // 32-byte Folded Reload
	ushll2	v8.2d, v27.4s, #0
	and	v29.16b, v29.16b, v3.16b
	ldr	q3, [sp, #368]                  // 16-byte Folded Reload
	ushll	v27.2d, v27.2s, #0
	cmgt	v5.4s, v13.4s, v5.4s
	cmgt	v4.4s, v13.4s, v4.4s
	ushll	v31.2d, v31.2s, #0
	and	v8.16b, v8.16b, v18.16b
	cmgt	v18.4s, v13.4s, v3.4s
	ldp	q11, q3, [sp, #688]             // 32-byte Folded Reload
	and	v30.16b, v30.16b, v11.16b
	ushll	v12.2d, v5.2s, #0
	ushll	v11.2d, v4.2s, #0
	and	v10.16b, v10.16b, v3.16b
	ldr	q3, [sp, #672]                  // 16-byte Folded Reload
	ushll2	v4.2d, v4.4s, #0
	ushll2	v5.2d, v5.4s, #0
	and	v27.16b, v27.16b, v3.16b
	ldr	q3, [sp, #656]                  // 16-byte Folded Reload
	orr	v28.16b, v30.16b, v28.16b
	orr	v30.16b, v9.16b, v8.16b
	and	v8.16b, v11.16b, v21.16b
	ushll	v11.2d, v18.2s, #0
	and	v31.16b, v31.16b, v3.16b
	ldr	q3, [sp, #624]                  // 16-byte Folded Reload
	orr	v29.16b, v10.16b, v29.16b
	ushll2	v18.2d, v18.4s, #0
	and	v9.16b, v12.16b, v3.16b
	ldr	q3, [sp, #384]                  // 16-byte Folded Reload
	orr	v27.16b, v31.16b, v27.16b
	cmgt	v12.4s, v13.4s, v3.4s
	ldr	q3, [sp, #336]                  // 16-byte Folded Reload
	cmgt	v21.4s, v13.4s, v3.4s
	orr	v3.16b, v30.16b, v28.16b
	orr	v28.16b, v9.16b, v8.16b
	ldr	q8, [sp, #640]                  // 16-byte Folded Reload
	ushll2	v31.2d, v12.4s, #0
	and	v30.16b, v11.16b, v20.16b
	orr	v27.16b, v27.16b, v29.16b
	ldr	q20, [sp, #352]                 // 16-byte Folded Reload
	and	v4.16b, v4.16b, v8.16b
	ldr	q8, [sp, #608]                  // 16-byte Folded Reload
	sshll2	v29.2d, v21.4s, #0
	and	v31.16b, v31.16b, v6.16b
	orr	v28.16b, v30.16b, v28.16b
	ushll	v30.2d, v12.2s, #0
	and	v5.16b, v5.16b, v8.16b
	sshll	v21.2d, v21.2s, #0
	cmgt	v20.4s, v13.4s, v20.4s
	and	v29.16b, v29.16b, v7.16b
	orr	v5.16b, v5.16b, v4.16b
	ldp	q6, q4, [sp, #576]              // 32-byte Folded Reload
	and	v21.16b, v21.16b, v19.16b
	sshll2	v8.2d, v20.4s, #0
	and	v18.16b, v18.16b, v4.16b
	orr	v4.16b, v28.16b, v27.16b
	and	v27.16b, v30.16b, v6.16b
	sshll2	v30.2d, v24.4s, #0
	orr	v28.16b, v29.16b, v31.16b
	and	v29.16b, v8.16b, v17.16b
	sshll2	v31.2d, v25.4s, #0
	sshll	v25.2d, v25.2s, #0
	orr	v5.16b, v18.16b, v5.16b
	sshll	v18.2d, v20.2s, #0
	orr	v21.16b, v21.16b, v27.16b
	and	v27.16b, v30.16b, v0.16b
	ldr	q0, [sp, #560]                  // 16-byte Folded Reload
	sshll	v20.2d, v24.2s, #0
	orr	v24.16b, v29.16b, v28.16b
	and	v28.16b, v31.16b, v1.16b
	sshll2	v29.2d, v23.4s, #0
	and	v18.16b, v18.16b, v0.16b
	ldr	q0, [sp, #320]                  // 16-byte Folded Reload
	sshll	v23.2d, v23.2s, #0
	and	v20.16b, v20.16b, v26.16b
	orr	v3.16b, v5.16b, v3.16b
	cmgt	v19.4s, v13.4s, v0.4s
	ldr	q0, [sp, #528]                  // 16-byte Folded Reload
	orr	v27.16b, v28.16b, v27.16b
	orr	v18.16b, v18.16b, v21.16b
	and	v23.16b, v23.16b, v22.16b
	and	v29.16b, v29.16b, v16.16b
	and	v25.16b, v25.16b, v0.16b
	ldp	q1, q0, [sp, #288]              // 32-byte Folded Reload
	sshll	v21.2d, v19.2s, #0
	sshll2	v19.2d, v19.4s, #0
	orr	v27.16b, v29.16b, v27.16b
	cmgt	v26.4s, v13.4s, v1.4s
	cmeq	v28.4s, v0.4s, #0
	cmgt	v22.4s, v13.4s, v0.4s
	ldr	q0, [sp, #544]                  // 16-byte Folded Reload
	orr	v20.16b, v25.16b, v20.16b
	and	v21.16b, v21.16b, v15.16b
	sshll	v25.2d, v26.2s, #0
	sshll2	v26.2d, v26.4s, #0
	and	v19.16b, v19.16b, v0.16b
	ldr	q0, [sp, #512]                  // 16-byte Folded Reload
	sshll2	v29.2d, v28.4s, #0
	sshll	v28.2d, v28.2s, #0
	orr	v20.16b, v23.16b, v20.16b
	orr	v5.16b, v21.16b, v18.16b
	and	v23.16b, v25.16b, v0.16b
	and	v25.16b, v26.16b, v2.16b
	sshll2	v26.2d, v22.4s, #0
	sshll	v22.2d, v22.2s, #0
	ldp	q1, q0, [sp]                    // 32-byte Folded Reload
	orr	v18.16b, v19.16b, v24.16b
	orr	v4.16b, v5.16b, v4.16b
	orr	v19.16b, v23.16b, v20.16b
	orr	v23.16b, v25.16b, v27.16b
	and	v20.16b, v28.16b, v0.16b
	and	v22.16b, v22.16b, v0.16b
	and	v21.16b, v29.16b, v1.16b
	ldp	q0, q2, [sp, #480]              // 32-byte Folded Reload
	and	v24.16b, v26.16b, v1.16b
	ldr	q1, [sp, #464]                  // 16-byte Folded Reload
	orr	v3.16b, v18.16b, v3.16b
	orr	v6.16b, v21.16b, v14.16b
	orr	v16.16b, v22.16b, v19.16b
	orr	v1.16b, v1.16b, v2.16b
	ldr	q2, [sp, #400]                  // 16-byte Folded Reload
	orr	v5.16b, v24.16b, v23.16b
	orr	v2.16b, v2.16b, v0.16b
	ldr	q0, [sp, #416]                  // 16-byte Folded Reload
	orr	v4.16b, v16.16b, v4.16b
	orr	v3.16b, v5.16b, v3.16b
	orr	v7.16b, v20.16b, v0.16b
	orr	v2.16b, v6.16b, v2.16b
	orr	v1.16b, v7.16b, v1.16b
	orr	v1.16b, v1.16b, v2.16b
	orr	v2.16b, v4.16b, v3.16b
	ext	v3.16b, v1.16b, v1.16b, #8
	ext	v4.16b, v2.16b, v2.16b, #8
	orr	v1.8b, v1.8b, v3.8b
	orr	v2.8b, v2.8b, v4.8b
	fmov	x13, d1
	fmov	x14, d2
	bic	x12, x13, x12
	and	x14, x14, x15
	orr	x13, x12, x15
	orr	x12, x14, x12
	and	x13, x13, x11
	and	x11, x12, x11
	str	x13, [x4], #8
	str	x11, [x3], #8
	cbnz	x8, .LBB0_2
// %bb.3:
	add	sp, sp, #736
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
