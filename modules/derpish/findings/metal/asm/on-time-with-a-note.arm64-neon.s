	.text
	.file	"on-time-with-a-note-k.c"
	.section	.rodata.cst16,"aM",@progbits,16
	.p2align	4, 0x0                          // -- Begin function derpish
.LCPI0_0:
	.xword	1152921504606846976             // 0x1000000000000000
	.xword	2305843009213693952             // 0x2000000000000000
.LCPI0_1:
	.xword	4611686018427387904             // 0x4000000000000000
	.xword	-9223372036854775808            // 0x8000000000000000
.LCPI0_2:
	.xword	288230376151711744              // 0x400000000000000
	.xword	576460752303423488              // 0x800000000000000
.LCPI0_3:
	.xword	72057594037927936               // 0x100000000000000
	.xword	144115188075855872              // 0x200000000000000
.LCPI0_4:
	.xword	4503599627370496                // 0x10000000000000
	.xword	9007199254740992                // 0x20000000000000
.LCPI0_5:
	.xword	18014398509481984               // 0x40000000000000
	.xword	36028797018963968               // 0x80000000000000
.LCPI0_6:
	.xword	1125899906842624                // 0x4000000000000
	.xword	2251799813685248                // 0x8000000000000
.LCPI0_7:
	.xword	281474976710656                 // 0x1000000000000
	.xword	562949953421312                 // 0x2000000000000
.LCPI0_8:
	.xword	17592186044416                  // 0x100000000000
	.xword	35184372088832                  // 0x200000000000
.LCPI0_9:
	.xword	70368744177664                  // 0x400000000000
	.xword	140737488355328                 // 0x800000000000
.LCPI0_10:
	.xword	4398046511104                   // 0x40000000000
	.xword	8796093022208                   // 0x80000000000
.LCPI0_11:
	.xword	1099511627776                   // 0x10000000000
	.xword	2199023255552                   // 0x20000000000
.LCPI0_12:
	.xword	68719476736                     // 0x1000000000
	.xword	137438953472                    // 0x2000000000
.LCPI0_13:
	.xword	274877906944                    // 0x4000000000
	.xword	549755813888                    // 0x8000000000
.LCPI0_14:
	.xword	17179869184                     // 0x400000000
	.xword	34359738368                     // 0x800000000
.LCPI0_15:
	.xword	4294967296                      // 0x100000000
	.xword	8589934592                      // 0x200000000
.LCPI0_16:
	.xword	268435456                       // 0x10000000
	.xword	536870912                       // 0x20000000
.LCPI0_17:
	.xword	1073741824                      // 0x40000000
	.xword	2147483648                      // 0x80000000
.LCPI0_18:
	.xword	67108864                        // 0x4000000
	.xword	134217728                       // 0x8000000
.LCPI0_19:
	.xword	16777216                        // 0x1000000
	.xword	33554432                        // 0x2000000
.LCPI0_20:
	.xword	1048576                         // 0x100000
	.xword	2097152                         // 0x200000
.LCPI0_21:
	.xword	4194304                         // 0x400000
	.xword	8388608                         // 0x800000
.LCPI0_22:
	.xword	262144                          // 0x40000
	.xword	524288                          // 0x80000
.LCPI0_23:
	.xword	65536                           // 0x10000
	.xword	131072                          // 0x20000
.LCPI0_24:
	.xword	4096                            // 0x1000
	.xword	8192                            // 0x2000
.LCPI0_25:
	.xword	16384                           // 0x4000
	.xword	32768                           // 0x8000
.LCPI0_26:
	.xword	1024                            // 0x400
	.xword	2048                            // 0x800
.LCPI0_27:
	.xword	256                             // 0x100
	.xword	512                             // 0x200
.LCPI0_28:
	.xword	16                              // 0x10
	.xword	32                              // 0x20
.LCPI0_29:
	.xword	64                              // 0x40
	.xword	128                             // 0x80
.LCPI0_30:
	.xword	1                               // 0x1
	.xword	2                               // 0x2
.LCPI0_31:
	.xword	4                               // 0x4
	.xword	8                               // 0x8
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
	sub	sp, sp, #624
	adrp	x10, .LCPI0_0
	adrp	x11, .LCPI0_1
	lsr	x9, x9, #6
	ldr	q0, [x10, :lo12:.LCPI0_0]
	adrp	x10, .LCPI0_2
	adrp	x12, .LCPI0_31
	ldr	x8, [sp, #704]
	add	x9, x9, #1
	mov	x13, #-1                        // =0xffffffffffffffff
	str	q0, [sp, #224]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_1]
	adrp	x11, .LCPI0_3
	str	q0, [sp, #208]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_2]
	adrp	x10, .LCPI0_4
	str	q0, [sp, #608]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_3]
	adrp	x11, .LCPI0_6
	str	q0, [sp, #592]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_4]
	adrp	x10, .LCPI0_5
	str	q0, [sp, #576]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_5]
	adrp	x10, .LCPI0_7
	str	q0, [sp, #560]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_6]
	adrp	x11, .LCPI0_9
	str	q0, [sp, #544]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_7]
	adrp	x10, .LCPI0_8
	str	q0, [sp, #528]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_8]
	adrp	x10, .LCPI0_10
	str	q0, [sp, #512]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_9]
	adrp	x11, .LCPI0_12
	str	q0, [sp, #496]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_10]
	adrp	x10, .LCPI0_11
	str	q0, [sp, #480]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_11]
	adrp	x10, .LCPI0_13
	str	q0, [sp, #464]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_12]
	adrp	x11, .LCPI0_15
	str	q0, [sp, #448]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_13]
	adrp	x10, .LCPI0_14
	str	q0, [sp, #432]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_14]
	adrp	x10, .LCPI0_16
	str	q0, [sp, #416]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_15]
	adrp	x11, .LCPI0_18
	str	q0, [sp, #400]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_16]
	adrp	x10, .LCPI0_17
	str	q0, [sp, #384]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_17]
	adrp	x10, .LCPI0_19
	str	q0, [sp, #368]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_18]
	adrp	x11, .LCPI0_21
	str	q0, [sp, #192]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_19]
	adrp	x10, .LCPI0_20
	str	q0, [sp, #176]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_20]
	adrp	x10, .LCPI0_22
	str	q0, [sp, #160]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_21]
	adrp	x11, .LCPI0_24
	ldp	q11, q12, [sp, #160]            // 32-byte Folded Reload
	str	q0, [sp, #144]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_22]
	adrp	x10, .LCPI0_23
	str	q0, [sp, #128]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_23]
	adrp	x10, .LCPI0_25
	ldp	q14, q15, [sp, #128]            // 32-byte Folded Reload
	str	q0, [sp, #112]                  // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_24]
	adrp	x11, .LCPI0_27
	str	q0, [sp, #352]                  // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_25]
	adrp	x10, .LCPI0_26
	str	q0, [sp, #96]                   // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_26]
	adrp	x10, .LCPI0_28
	ldr	q13, [sp, #96]                  // 16-byte Folded Reload
	str	q0, [sp, #80]                   // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_27]
	adrp	x11, .LCPI0_30
	str	q0, [sp, #64]                   // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_28]
	adrp	x10, .LCPI0_29
	ldr	q10, [sp, #64]                  // 16-byte Folded Reload
	str	q0, [sp, #48]                   // 16-byte Folded Spill
	ldr	q0, [x10, :lo12:.LCPI0_29]
	add	x10, x4, #128
	str	q0, [sp, #32]                   // 16-byte Folded Spill
	ldr	q0, [x11, :lo12:.LCPI0_30]
	add	x11, x2, #128
	str	q0, [sp, #16]                   // 16-byte Folded Spill
	ldr	q0, [x12, :lo12:.LCPI0_31]
	add	x12, x0, #128
	str	q0, [sp]                        // 16-byte Folded Spill
.LBB0_2:                                // =>This Inner Loop Header: Depth=1
	ldp	q1, q3, [x12, #96]
	lsl	x14, x13, x6
	ldp	q4, q2, [x11, #80]
	cmp	x6, #63
	ldr	q5, [x11, #112]
	ldr	q0, [sp, #608]                  // 16-byte Folded Reload
	csinv	x14, x13, x14, gt
	ldr	q7, [x11, #64]
	ldp	q24, q23, [x11, #-96]
	cmgt	v2.4s, v2.4s, v1.4s
	ldp	q6, q1, [x12, #64]
	ldp	q28, q27, [x12, #-64]
	sub	x6, x6, #64
	ldp	q30, q29, [x11, #-64]
	subs	x9, x9, #1
	cmgt	v4.4s, v4.4s, v1.4s
	cmgt	v1.4s, v5.4s, v3.4s
	sshll2	v3.2d, v2.4s, #0
	cmgt	v16.4s, v7.4s, v6.4s
	sshll	v6.2d, v2.2s, #0
	ldp	q19, q2, [x11, #32]
	and	v0.16b, v3.16b, v0.16b
	ldp	q18, q5, [x12, #32]
	sshll2	v17.2d, v4.4s, #0
	sshll	v4.2d, v4.2s, #0
	sshll	v31.2d, v16.2s, #0
	sshll2	v16.2d, v16.4s, #0
	ldr	x15, [x5], #8
	stp	q0, q1, [sp, #320]              // 32-byte Folded Spill
	ldr	q0, [sp, #592]                  // 16-byte Folded Reload
	cmgt	v5.4s, v2.4s, v5.4s
	ldr	x16, [x1], #8
	and	x15, x15, x14
	and	v0.16b, v6.16b, v0.16b
	ldr	x17, [x3], #8
	and	x16, x16, x17
	eor	x17, x15, x14
	str	q0, [sp, #304]                  // 16-byte Folded Spill
	ldp	q0, q2, [sp, #560]              // 32-byte Folded Reload
	and	x16, x16, x14
	and	v1.16b, v4.16b, v2.16b
	cmgt	v4.4s, v19.4s, v18.4s
	ldp	q18, q20, [x12]
	ldp	q19, q6, [x11]
	and	v0.16b, v17.16b, v0.16b
	ldp	q7, q17, [sp, #32]              // 32-byte Folded Reload
	cmgt	v6.4s, v6.4s, v20.4s
	ldp	q22, q20, [x12, #-96]
	cmgt	v21.4s, v19.4s, v18.4s
	ldp	q18, q26, [x12, #-128]
	ldp	q19, q25, [x11, #-128]
	stp	q0, q1, [sp, #240]              // 32-byte Folded Spill
	cmgt	v20.4s, v23.4s, v20.4s
	cmgt	v22.4s, v24.4s, v22.4s
	ldr	q0, [sp, #352]                  // 16-byte Folded Reload
	ldp	q2, q1, [sp]                    // 32-byte Folded Reload
	sshll	v9.2d, v21.2s, #0
	cmgt	v23.4s, v25.4s, v26.4s
	cmgt	v18.4s, v19.4s, v18.4s
	sshll2	v21.2d, v21.4s, #0
	ldp	q24, q19, [x12, #-32]
	add	x12, x12, #256
	ldp	q26, q25, [x11, #-32]
	add	x11, x11, #256
	cmgt	v25.4s, v25.4s, v19.4s
	cmgt	v19.4s, v29.4s, v27.4s
	ushll	v27.2d, v20.2s, #0
	cmgt	v24.4s, v26.4s, v24.4s
	cmgt	v26.4s, v30.4s, v28.4s
	ushll	v29.2d, v23.2s, #0
	ushll	v30.2d, v18.2s, #0
	ushll	v28.2d, v22.2s, #0
	ushll2	v23.2d, v23.4s, #0
	and	v27.16b, v27.16b, v0.16b
	ldp	q0, q3, [sp, #528]              // 32-byte Folded Reload
	ushll2	v18.2d, v18.4s, #0
	and	v29.16b, v29.16b, v17.16b
	ushll2	v20.2d, v20.4s, #0
	and	v30.16b, v30.16b, v1.16b
	ushll2	v22.2d, v22.4s, #0
	and	v28.16b, v28.16b, v10.16b
	and	v16.16b, v16.16b, v3.16b
	ldr	q3, [sp, #80]                   // 16-byte Folded Reload
	and	v23.16b, v23.16b, v7.16b
	and	v8.16b, v18.16b, v2.16b
	and	v18.16b, v31.16b, v0.16b
	and	v20.16b, v20.16b, v13.16b
	orr	v29.16b, v29.16b, v30.16b
	sshll	v30.2d, v5.2s, #0
	and	v31.16b, v22.16b, v3.16b
	orr	v27.16b, v27.16b, v28.16b
	ldr	q0, [sp, #512]                  // 16-byte Folded Reload
	ushll2	v28.2d, v19.4s, #0
	orr	v22.16b, v23.16b, v8.16b
	ushll	v8.2d, v19.2s, #0
	ushll2	v23.2d, v26.4s, #0
	and	v19.16b, v30.16b, v0.16b
	ldr	q0, [sp, #400]                  // 16-byte Folded Reload
	orr	v31.16b, v20.16b, v31.16b
	orr	v20.16b, v27.16b, v29.16b
	ushll	v27.2d, v25.2s, #0
	ushll	v26.2d, v26.2s, #0
	and	v30.16b, v9.16b, v0.16b
	ldr	q0, [sp, #384]                  // 16-byte Folded Reload
	and	v29.16b, v8.16b, v11.16b
	ldr	q8, [sp, #112]                  // 16-byte Folded Reload
	ushll2	v25.2d, v25.4s, #0
	and	v28.16b, v28.16b, v15.16b
	and	v27.16b, v27.16b, v0.16b
	ldr	q0, [sp, #416]                  // 16-byte Folded Reload
	and	v23.16b, v23.16b, v14.16b
	and	v26.16b, v26.16b, v8.16b
	sshll2	v5.2d, v5.4s, #0
	ldr	q9, [sp, #192]                  // 16-byte Folded Reload
	and	v21.16b, v21.16b, v0.16b
	ldr	q0, [sp, #368]                  // 16-byte Folded Reload
	orr	v22.16b, v31.16b, v22.16b
	orr	v23.16b, v28.16b, v23.16b
	ushll	v28.2d, v24.2s, #0
	orr	v27.16b, v30.16b, v27.16b
	and	v25.16b, v25.16b, v0.16b
	ldr	q0, [sp, #496]                  // 16-byte Folded Reload
	orr	v26.16b, v29.16b, v26.16b
	sshll	v29.2d, v6.2s, #0
	sshll	v30.2d, v4.2s, #0
	ushll2	v24.2d, v24.4s, #0
	and	v5.16b, v5.16b, v0.16b
	ldr	q0, [sp, #448]                  // 16-byte Folded Reload
	and	v28.16b, v28.16b, v12.16b
	sshll2	v6.2d, v6.4s, #0
	sshll2	v4.2d, v4.4s, #0
	orr	v21.16b, v21.16b, v25.16b
	and	v29.16b, v29.16b, v0.16b
	ldr	q0, [sp, #464]                  // 16-byte Folded Reload
	and	v24.16b, v24.16b, v9.16b
	orr	v26.16b, v28.16b, v26.16b
	ldp	q25, q28, [x10, #-128]
	and	v30.16b, v30.16b, v0.16b
	ldr	q0, [sp, #432]                  // 16-byte Folded Reload
	orr	v18.16b, v18.16b, v19.16b
	orr	v23.16b, v24.16b, v23.16b
	orr	v24.16b, v29.16b, v27.16b
	and	v6.16b, v6.16b, v0.16b
	ldr	q0, [sp, #480]                  // 16-byte Folded Reload
	and	v27.16b, v4.16b, v0.16b
	orr	v4.16b, v26.16b, v20.16b
	movi	v0.4s, #2
	orr	v20.16b, v6.16b, v21.16b
	orr	v21.16b, v16.16b, v5.16b
	orr	v6.16b, v30.16b, v24.16b
	str	q4, [sp, #288]                  // 16-byte Folded Spill
	orr	v4.16b, v23.16b, v22.16b
	cmgt	v25.4s, v0.4s, v25.4s
	orr	v16.16b, v27.16b, v20.16b
	cmgt	v22.4s, v0.4s, v28.4s
	ldp	q23, q20, [x10, #-96]
	str	q4, [sp, #272]                  // 16-byte Folded Spill
	ldr	q4, [sp, #240]                  // 16-byte Folded Reload
	ushll	v19.2d, v25.2s, #0
	ldp	q28, q31, [x10, #-32]
	orr	v5.16b, v4.16b, v21.16b
	ldr	q4, [sp, #256]                  // 16-byte Folded Reload
	cmgt	v21.4s, v0.4s, v23.4s
	cmgt	v20.4s, v0.4s, v20.4s
	ushll2	v23.2d, v22.4s, #0
	ushll	v22.2d, v22.2s, #0
	orr	v4.16b, v4.16b, v18.16b
	ushll2	v18.2d, v25.4s, #0
	and	v19.16b, v19.16b, v1.16b
	ldp	q24, q25, [x10, #-64]
	ushll	v26.2d, v21.2s, #0
	ushll2	v21.2d, v21.4s, #0
	ushll	v27.2d, v20.2s, #0
	ushll2	v20.2d, v20.4s, #0
	ldr	q1, [sp, #352]                  // 16-byte Folded Reload
	and	v18.16b, v18.16b, v2.16b
	and	v22.16b, v22.16b, v17.16b
	cmgt	v24.4s, v0.4s, v24.4s
	cmgt	v25.4s, v0.4s, v25.4s
	and	v23.16b, v23.16b, v7.16b
	and	v21.16b, v21.16b, v3.16b
	and	v26.16b, v26.16b, v10.16b
	and	v27.16b, v27.16b, v1.16b
	and	v20.16b, v20.16b, v13.16b
	cmgt	v28.4s, v0.4s, v28.4s
	orr	v19.16b, v22.16b, v19.16b
	ushll	v29.2d, v24.2s, #0
	ushll	v30.2d, v25.2s, #0
	orr	v18.16b, v23.16b, v18.16b
	ushll2	v23.2d, v24.4s, #0
	ushll2	v24.2d, v25.4s, #0
	orr	v20.16b, v20.16b, v21.16b
	orr	v21.16b, v27.16b, v26.16b
	ushll	v26.2d, v28.2s, #0
	and	v22.16b, v29.16b, v8.16b
	and	v25.16b, v30.16b, v11.16b
	ldp	q27, q29, [x10]
	and	v23.16b, v23.16b, v14.16b
	and	v24.16b, v24.16b, v15.16b
	ldp	q2, q1, [sp, #304]              // 32-byte Folded Reload
	orr	v22.16b, v25.16b, v22.16b
	ushll2	v25.2d, v28.4s, #0
	cmgt	v28.4s, v0.4s, v31.4s
	cmgt	v27.4s, v0.4s, v27.4s
	and	v26.16b, v26.16b, v12.16b
	orr	v7.16b, v20.16b, v18.16b
	orr	v3.16b, v2.16b, v4.16b
	orr	v2.16b, v1.16b, v5.16b
	orr	v17.16b, v21.16b, v19.16b
	orr	v19.16b, v24.16b, v23.16b
	ushll	v20.2d, v28.2s, #0
	and	v21.16b, v25.16b, v9.16b
	sshll	v23.2d, v27.2s, #0
	ldp	q4, q1, [sp, #384]              // 32-byte Folded Reload
	orr	v22.16b, v26.16b, v22.16b
	ushll2	v24.2d, v28.4s, #0
	cmgt	v28.4s, v0.4s, v29.4s
	ldp	q18, q25, [x10, #32]
	sshll2	v26.2d, v27.4s, #0
	and	v20.16b, v20.16b, v4.16b
	and	v23.16b, v23.16b, v1.16b
	ldr	q1, [sp, #368]                  // 16-byte Folded Reload
	orr	v17.16b, v22.16b, v17.16b
	ldp	q27, q22, [x10, #64]
	cmgt	v25.4s, v0.4s, v25.4s
	orr	v19.16b, v21.16b, v19.16b
	and	v21.16b, v24.16b, v1.16b
	ldp	q4, q1, [sp, #416]              // 32-byte Folded Reload
	orr	v20.16b, v23.16b, v20.16b
	sshll2	v23.2d, v28.4s, #0
	cmgt	v27.4s, v0.4s, v27.4s
	sshll	v28.2d, v28.2s, #0
	cmgt	v22.4s, v0.4s, v22.4s
	ldp	q30, q31, [x10, #96]
	and	v24.16b, v26.16b, v4.16b
	sshll2	v26.2d, v25.4s, #0
	sshll	v25.2d, v25.2s, #0
	and	v23.16b, v23.16b, v1.16b
	ldr	q1, [sp, #496]                  // 16-byte Folded Reload
	sshll2	v29.2d, v27.4s, #0
	cmgt	v18.4s, v0.4s, v18.4s
	cmgt	v30.4s, v0.4s, v30.4s
	orr	v7.16b, v19.16b, v7.16b
	and	v26.16b, v26.16b, v1.16b
	ldr	q1, [sp, #544]                  // 16-byte Folded Reload
	orr	v21.16b, v24.16b, v21.16b
	sshll	v24.2d, v27.2s, #0
	add	x10, x10, #256
	and	v27.16b, v29.16b, v1.16b
	ldr	q1, [sp, #448]                  // 16-byte Folded Reload
	sshll2	v29.2d, v22.4s, #0
	sshll	v22.2d, v22.2s, #0
	orr	v21.16b, v23.16b, v21.16b
	and	v28.16b, v28.16b, v1.16b
	ldp	q4, q1, [sp, #512]              // 32-byte Folded Reload
	orr	v23.16b, v27.16b, v26.16b
	sshll	v27.2d, v18.2s, #0
	sshll2	v18.2d, v18.4s, #0
	and	v25.16b, v25.16b, v4.16b
	and	v24.16b, v24.16b, v1.16b
	orr	v20.16b, v28.16b, v20.16b
	ldp	q4, q1, [sp, #560]              // 32-byte Folded Reload
	cmgt	v28.4s, v0.4s, v31.4s
	ldr	q0, [sp, #336]                  // 16-byte Folded Reload
	orr	v24.16b, v24.16b, v25.16b
	sshll	v25.2d, v30.2s, #0
	and	v26.16b, v29.16b, v4.16b
	and	v22.16b, v22.16b, v1.16b
	sshll2	v29.2d, v0.4s, #0
	ldp	q1, q4, [sp, #464]              // 32-byte Folded Reload
	orr	v23.16b, v26.16b, v23.16b
	sshll2	v26.2d, v30.4s, #0
	orr	v22.16b, v22.16b, v24.16b
	and	v18.16b, v18.16b, v4.16b
	and	v27.16b, v27.16b, v1.16b
	sshll	v1.2d, v0.2s, #0
	ldp	q4, q0, [sp, #592]              // 32-byte Folded Reload
	orr	v19.16b, v27.16b, v20.16b
	orr	v18.16b, v18.16b, v21.16b
	and	v24.16b, v25.16b, v4.16b
	and	v25.16b, v26.16b, v0.16b
	sshll2	v26.2d, v28.4s, #0
	sshll	v28.2d, v28.2s, #0
	ldp	q0, q5, [sp, #272]              // 32-byte Folded Reload
	orr	v20.16b, v24.16b, v22.16b
	ldp	q27, q24, [sp, #208]            // 32-byte Folded Reload
	orr	v22.16b, v25.16b, v23.16b
	orr	v4.16b, v6.16b, v5.16b
	orr	v5.16b, v16.16b, v0.16b
	orr	v6.16b, v18.16b, v7.16b
	and	v1.16b, v1.16b, v24.16b
	and	v21.16b, v29.16b, v27.16b
	and	v23.16b, v28.16b, v24.16b
	and	v24.16b, v26.16b, v27.16b
	orr	v2.16b, v21.16b, v2.16b
	orr	v1.16b, v1.16b, v3.16b
	orr	v3.16b, v19.16b, v17.16b
	orr	v7.16b, v24.16b, v22.16b
	orr	v16.16b, v23.16b, v20.16b
	orr	v2.16b, v2.16b, v5.16b
	orr	v1.16b, v1.16b, v4.16b
	orr	v4.16b, v7.16b, v6.16b
	orr	v3.16b, v16.16b, v3.16b
	orr	v1.16b, v1.16b, v2.16b
	orr	v2.16b, v3.16b, v4.16b
	ext	v3.16b, v1.16b, v1.16b, #8
	ext	v4.16b, v2.16b, v2.16b, #8
	orr	v1.8b, v1.8b, v3.8b
	orr	v2.8b, v2.8b, v4.8b
	fmov	x18, d2
	and	x15, x18, x15
	fmov	x18, d1
	orr	x15, x15, x17
	eor	x14, x15, x14
	orr	x15, x15, x16
	and	x17, x16, x18
	str	x15, [x8], #8
	bic	x14, x14, x17
	and	x14, x14, x16
	str	x14, [x7], #8
	b.ne	.LBB0_2
// %bb.3:
	add	sp, sp, #624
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
