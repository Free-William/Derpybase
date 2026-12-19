	.text
	.file	"pay-week.c"
	.functype	derpish (i32, i32, i32, i32, i32, i32) -> ()
	.section	.text.derpish,"",@
	.hidden	derpish                         # -- Begin function derpish
	.globl	derpish
	.type	derpish,@function
derpish:                                # @derpish
	.functype	derpish (i32, i32, i32, i32, i32, i32) -> ()
	.local  	i32, i32, i32, i32, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128
# %bb.0:
	block   	
	local.get	2
	i32.const	1
	i32.lt_s
	br_if   	0                               # 0: down to label0
# %bb.1:
	i32.const	0
	local.set	6
	local.get	2
	local.set	7
	i32.const	0
	local.set	8
.LBB0_2:                                # =>This Inner Loop Header: Depth=1
	loop    	                                # label1:
	local.get	0
	local.get	8
	i32.add 
	local.tee	9
	i32.const	16
	i32.add 
	v128.load	0:p2align=2
	local.set	10
	local.get	9
	i32.const	32
	i32.add 
	v128.load	0:p2align=2
	local.set	11
	local.get	9
	i32.const	48
	i32.add 
	v128.load	0:p2align=2
	local.set	12
	local.get	9
	i32.const	64
	i32.add 
	v128.load	0:p2align=2
	local.set	13
	local.get	9
	i32.const	80
	i32.add 
	v128.load	0:p2align=2
	local.set	14
	local.get	9
	i32.const	96
	i32.add 
	v128.load	0:p2align=2
	local.set	15
	local.get	9
	i32.const	112
	i32.add 
	v128.load	0:p2align=2
	local.set	16
	local.get	9
	i32.const	128
	i32.add 
	v128.load	0:p2align=2
	local.set	17
	local.get	9
	i32.const	144
	i32.add 
	v128.load	0:p2align=2
	local.set	18
	local.get	9
	i32.const	160
	i32.add 
	v128.load	0:p2align=2
	local.set	19
	local.get	9
	i32.const	176
	i32.add 
	v128.load	0:p2align=2
	local.set	20
	local.get	9
	i32.const	192
	i32.add 
	v128.load	0:p2align=2
	local.set	21
	local.get	9
	i32.const	208
	i32.add 
	v128.load	0:p2align=2
	local.set	22
	local.get	9
	i32.const	224
	i32.add 
	v128.load	0:p2align=2
	local.set	23
	local.get	9
	i32.const	240
	i32.add 
	v128.load	0:p2align=2
	local.set	24
	local.get	9
	v128.load	0:p2align=2
	local.set	25
	local.get	4
	local.get	1
	i64.load	0
	i64.const	-1
	i64.const	-1
	local.get	7
	i64.extend_i32_u
	i64.shl 
	i64.const	-1
	i64.xor 
	local.get	7
	i32.const	63
	i32.gt_s
	i64.select
	i64.and 
	i64.store	0
	local.get	5
	local.get	8
	i32.add 
	local.tee	9
	local.get	25
	local.get	25
	v128.const	3, 3, 3, 3
	local.tee	26
	i32x4.add
	local.tee	27
	i32x4.extract_lane	0
	i32.const	7
	i32.rem_s
	i32x4.splat
	local.get	27
	i32x4.extract_lane	1
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	1
	local.get	27
	i32x4.extract_lane	2
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	2
	local.get	27
	i32x4.extract_lane	3
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	3
	local.tee	28
	v128.const	7, 7, 7, 7
	local.tee	27
	i32x4.add
	local.get	28
	local.get	28
	v128.const	-8, -8, -8, -8
	local.tee	29
	i32x4.gt_u
	v128.bitselect
	i32x4.sub
	v128.store	0:p2align=2
	local.get	9
	i32.const	240
	i32.add 
	local.get	24
	local.get	24
	local.get	26
	i32x4.add
	local.tee	25
	i32x4.extract_lane	0
	i32.const	7
	i32.rem_s
	i32x4.splat
	local.get	25
	i32x4.extract_lane	1
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	1
	local.get	25
	i32x4.extract_lane	2
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	2
	local.get	25
	i32x4.extract_lane	3
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	3
	local.tee	25
	local.get	27
	i32x4.add
	local.get	25
	local.get	25
	local.get	29
	i32x4.gt_u
	v128.bitselect
	i32x4.sub
	v128.store	0:p2align=2
	local.get	9
	i32.const	224
	i32.add 
	local.get	23
	local.get	23
	local.get	26
	i32x4.add
	local.tee	25
	i32x4.extract_lane	0
	i32.const	7
	i32.rem_s
	i32x4.splat
	local.get	25
	i32x4.extract_lane	1
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	1
	local.get	25
	i32x4.extract_lane	2
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	2
	local.get	25
	i32x4.extract_lane	3
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	3
	local.tee	25
	local.get	27
	i32x4.add
	local.get	25
	local.get	25
	local.get	29
	i32x4.gt_u
	v128.bitselect
	i32x4.sub
	v128.store	0:p2align=2
	local.get	9
	i32.const	208
	i32.add 
	local.get	22
	local.get	22
	local.get	26
	i32x4.add
	local.tee	25
	i32x4.extract_lane	0
	i32.const	7
	i32.rem_s
	i32x4.splat
	local.get	25
	i32x4.extract_lane	1
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	1
	local.get	25
	i32x4.extract_lane	2
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	2
	local.get	25
	i32x4.extract_lane	3
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	3
	local.tee	25
	local.get	27
	i32x4.add
	local.get	25
	local.get	25
	local.get	29
	i32x4.gt_u
	v128.bitselect
	i32x4.sub
	v128.store	0:p2align=2
	local.get	9
	i32.const	192
	i32.add 
	local.get	21
	local.get	21
	local.get	26
	i32x4.add
	local.tee	25
	i32x4.extract_lane	0
	i32.const	7
	i32.rem_s
	i32x4.splat
	local.get	25
	i32x4.extract_lane	1
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	1
	local.get	25
	i32x4.extract_lane	2
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	2
	local.get	25
	i32x4.extract_lane	3
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	3
	local.tee	25
	local.get	27
	i32x4.add
	local.get	25
	local.get	25
	local.get	29
	i32x4.gt_u
	v128.bitselect
	i32x4.sub
	v128.store	0:p2align=2
	local.get	9
	i32.const	176
	i32.add 
	local.get	20
	local.get	20
	local.get	26
	i32x4.add
	local.tee	25
	i32x4.extract_lane	0
	i32.const	7
	i32.rem_s
	i32x4.splat
	local.get	25
	i32x4.extract_lane	1
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	1
	local.get	25
	i32x4.extract_lane	2
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	2
	local.get	25
	i32x4.extract_lane	3
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	3
	local.tee	25
	local.get	27
	i32x4.add
	local.get	25
	local.get	25
	local.get	29
	i32x4.gt_u
	v128.bitselect
	i32x4.sub
	v128.store	0:p2align=2
	local.get	9
	i32.const	160
	i32.add 
	local.get	19
	local.get	19
	local.get	26
	i32x4.add
	local.tee	25
	i32x4.extract_lane	0
	i32.const	7
	i32.rem_s
	i32x4.splat
	local.get	25
	i32x4.extract_lane	1
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	1
	local.get	25
	i32x4.extract_lane	2
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	2
	local.get	25
	i32x4.extract_lane	3
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	3
	local.tee	25
	local.get	27
	i32x4.add
	local.get	25
	local.get	25
	local.get	29
	i32x4.gt_u
	v128.bitselect
	i32x4.sub
	v128.store	0:p2align=2
	local.get	9
	i32.const	144
	i32.add 
	local.get	18
	local.get	18
	local.get	26
	i32x4.add
	local.tee	25
	i32x4.extract_lane	0
	i32.const	7
	i32.rem_s
	i32x4.splat
	local.get	25
	i32x4.extract_lane	1
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	1
	local.get	25
	i32x4.extract_lane	2
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	2
	local.get	25
	i32x4.extract_lane	3
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	3
	local.tee	25
	local.get	27
	i32x4.add
	local.get	25
	local.get	25
	local.get	29
	i32x4.gt_u
	v128.bitselect
	i32x4.sub
	v128.store	0:p2align=2
	local.get	9
	i32.const	128
	i32.add 
	local.get	17
	local.get	17
	local.get	26
	i32x4.add
	local.tee	25
	i32x4.extract_lane	0
	i32.const	7
	i32.rem_s
	i32x4.splat
	local.get	25
	i32x4.extract_lane	1
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	1
	local.get	25
	i32x4.extract_lane	2
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	2
	local.get	25
	i32x4.extract_lane	3
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	3
	local.tee	25
	local.get	27
	i32x4.add
	local.get	25
	local.get	25
	local.get	29
	i32x4.gt_u
	v128.bitselect
	i32x4.sub
	v128.store	0:p2align=2
	local.get	9
	i32.const	112
	i32.add 
	local.get	16
	local.get	16
	local.get	26
	i32x4.add
	local.tee	25
	i32x4.extract_lane	0
	i32.const	7
	i32.rem_s
	i32x4.splat
	local.get	25
	i32x4.extract_lane	1
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	1
	local.get	25
	i32x4.extract_lane	2
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	2
	local.get	25
	i32x4.extract_lane	3
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	3
	local.tee	25
	local.get	27
	i32x4.add
	local.get	25
	local.get	25
	local.get	29
	i32x4.gt_u
	v128.bitselect
	i32x4.sub
	v128.store	0:p2align=2
	local.get	9
	i32.const	96
	i32.add 
	local.get	15
	local.get	15
	local.get	26
	i32x4.add
	local.tee	25
	i32x4.extract_lane	0
	i32.const	7
	i32.rem_s
	i32x4.splat
	local.get	25
	i32x4.extract_lane	1
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	1
	local.get	25
	i32x4.extract_lane	2
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	2
	local.get	25
	i32x4.extract_lane	3
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	3
	local.tee	25
	local.get	27
	i32x4.add
	local.get	25
	local.get	25
	local.get	29
	i32x4.gt_u
	v128.bitselect
	i32x4.sub
	v128.store	0:p2align=2
	local.get	9
	i32.const	80
	i32.add 
	local.get	14
	local.get	14
	local.get	26
	i32x4.add
	local.tee	25
	i32x4.extract_lane	0
	i32.const	7
	i32.rem_s
	i32x4.splat
	local.get	25
	i32x4.extract_lane	1
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	1
	local.get	25
	i32x4.extract_lane	2
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	2
	local.get	25
	i32x4.extract_lane	3
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	3
	local.tee	25
	local.get	27
	i32x4.add
	local.get	25
	local.get	25
	local.get	29
	i32x4.gt_u
	v128.bitselect
	i32x4.sub
	v128.store	0:p2align=2
	local.get	9
	i32.const	64
	i32.add 
	local.get	13
	local.get	13
	local.get	26
	i32x4.add
	local.tee	25
	i32x4.extract_lane	0
	i32.const	7
	i32.rem_s
	i32x4.splat
	local.get	25
	i32x4.extract_lane	1
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	1
	local.get	25
	i32x4.extract_lane	2
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	2
	local.get	25
	i32x4.extract_lane	3
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	3
	local.tee	25
	local.get	27
	i32x4.add
	local.get	25
	local.get	25
	local.get	29
	i32x4.gt_u
	v128.bitselect
	i32x4.sub
	v128.store	0:p2align=2
	local.get	9
	i32.const	48
	i32.add 
	local.get	12
	local.get	12
	local.get	26
	i32x4.add
	local.tee	25
	i32x4.extract_lane	0
	i32.const	7
	i32.rem_s
	i32x4.splat
	local.get	25
	i32x4.extract_lane	1
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	1
	local.get	25
	i32x4.extract_lane	2
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	2
	local.get	25
	i32x4.extract_lane	3
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	3
	local.tee	25
	local.get	27
	i32x4.add
	local.get	25
	local.get	25
	local.get	29
	i32x4.gt_u
	v128.bitselect
	i32x4.sub
	v128.store	0:p2align=2
	local.get	9
	i32.const	32
	i32.add 
	local.get	11
	local.get	11
	local.get	26
	i32x4.add
	local.tee	25
	i32x4.extract_lane	0
	i32.const	7
	i32.rem_s
	i32x4.splat
	local.get	25
	i32x4.extract_lane	1
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	1
	local.get	25
	i32x4.extract_lane	2
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	2
	local.get	25
	i32x4.extract_lane	3
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	3
	local.tee	25
	local.get	27
	i32x4.add
	local.get	25
	local.get	25
	local.get	29
	i32x4.gt_u
	v128.bitselect
	i32x4.sub
	v128.store	0:p2align=2
	local.get	9
	i32.const	16
	i32.add 
	local.get	10
	local.get	10
	local.get	26
	i32x4.add
	local.tee	26
	i32x4.extract_lane	0
	i32.const	7
	i32.rem_s
	i32x4.splat
	local.get	26
	i32x4.extract_lane	1
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	1
	local.get	26
	i32x4.extract_lane	2
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	2
	local.get	26
	i32x4.extract_lane	3
	i32.const	7
	i32.rem_s
	i32x4.replace_lane	3
	local.tee	26
	local.get	27
	i32x4.add
	local.get	26
	local.get	26
	local.get	29
	i32x4.gt_u
	v128.bitselect
	i32x4.sub
	v128.store	0:p2align=2
	local.get	7
	i32.const	-64
	i32.add 
	local.set	7
	local.get	8
	i32.const	256
	i32.add 
	local.set	8
	local.get	1
	i32.const	8
	i32.add 
	local.set	1
	local.get	4
	i32.const	8
	i32.add 
	local.set	4
	local.get	6
	i32.const	64
	i32.add 
	local.tee	6
	local.get	2
	i32.lt_s
	br_if   	0                               # 0: up to label1
.LBB0_3:
	end_loop
	end_block                               # label0:
                                        # fallthrough-return
	end_function
                                        # -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	.custom_section.producers,"",@
	.int8	1
	.int8	12
	.ascii	"processed-by"
	.int8	1
	.int8	12
	.ascii	"Ubuntu clang"
	.int8	17
	.ascii	"18.1.3 (1ubuntu1)"
	.section	.text.derpish,"",@
	.section	.custom_section.target_features,"",@
	.int8	3
	.int8	43
	.int8	15
	.ascii	"mutable-globals"
	.int8	43
	.int8	8
	.ascii	"sign-ext"
	.int8	43
	.int8	7
	.ascii	"simd128"
	.section	.text.derpish,"",@
