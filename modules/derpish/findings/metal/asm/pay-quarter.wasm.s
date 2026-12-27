	.text
	.file	"pay-quarter.c"
	.globaltype	__stack_pointer, i32
	.functype	derpish (i32, i32, i32, i32, i32, i32) -> ()
	.section	.text.derpish,"",@
	.hidden	derpish                         # -- Begin function derpish
	.globl	derpish
	.type	derpish,@function
derpish:                                # @derpish
	.functype	derpish (i32, i32, i32, i32, i32, i32) -> ()
	.local  	i32, i32, i64, i32, i64, i32, i64, i32, v128, v128, v128, v128, i32, i32, i32, i32
# %bb.0:
	global.get	__stack_pointer
	i32.const	256
	i32.sub 
	local.tee	6
	global.set	__stack_pointer
	block   	
	local.get	2
	i32.const	1
	i32.lt_s
	br_if   	0                               # 0: down to label0
# %bb.1:
	i32.const	0
	local.set	7
	i64.const	0
	local.set	8
.LBB0_2:                                # =>This Loop Header: Depth=1
                                        #     Child Loop BB0_3 Depth 2
	loop    	                                # label1:
	i64.const	-1
	local.get	2
	local.get	7
	i32.sub 
	local.tee	9
	i64.extend_i32_u
	i64.shl 
	i64.const	-1
	i64.xor 
	local.set	10
	local.get	1
	local.get	8
	i32.wrap_i64
	i32.const	3
	i32.shl 
	local.tee	11
	i32.add 
	i64.load	0
	local.set	12
	i32.const	0
	local.set	13
.LBB0_3:                                #   Parent Loop BB0_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	loop    	                                # label2:
	local.get	6
	local.get	13
	i32.add 
	local.get	0
	local.get	13
	i32.add 
	v128.load	0:p2align=2
	local.tee	14
	v128.const	1073741824, 1073741824, 1073741824, 1073741824
	i32x4.min_s
	v128.const	-1073741824, -1073741824, -1073741824, -1073741824
	i32x4.max_s
	local.tee	15
	v128.const	719468, 719468, 719468, 719468
	i32x4.add
	local.tee	16
	local.get	15
	v128.const	573372, 573372, 573372, 573372
	i32x4.add
	local.get	14
	v128.const	-719469, -719469, -719469, -719469
	i32x4.gt_s
	v128.bitselect
	local.tee	14
	i32x4.extract_lane	0
	i32.const	146097
	i32.div_s
	i32x4.splat
	local.get	14
	i32x4.extract_lane	1
	i32.const	146097
	i32.div_s
	i32x4.replace_lane	1
	local.get	14
	i32x4.extract_lane	2
	i32.const	146097
	i32.div_s
	i32x4.replace_lane	2
	local.get	14
	i32x4.extract_lane	3
	i32.const	146097
	i32.div_s
	i32x4.replace_lane	3
	local.tee	17
	v128.const	-146097, -146097, -146097, -146097
	i32x4.mul
	local.get	16
	i32x4.add
	local.tee	14
	i32x4.extract_lane	0
	local.tee	18
	i32.const	-1460
	i32.div_s
	i32x4.splat
	local.get	14
	i32x4.extract_lane	1
	local.tee	19
	i32.const	-1460
	i32.div_s
	i32x4.replace_lane	1
	local.get	14
	i32x4.extract_lane	2
	local.tee	20
	i32.const	-1460
	i32.div_s
	i32x4.replace_lane	2
	local.get	14
	i32x4.extract_lane	3
	local.tee	21
	i32.const	-1460
	i32.div_s
	i32x4.replace_lane	3
	local.get	14
	i32x4.add
	local.get	18
	i32.const	36524
	i32.div_s
	i32x4.splat
	local.get	19
	i32.const	36524
	i32.div_s
	i32x4.replace_lane	1
	local.get	20
	i32.const	36524
	i32.div_s
	i32x4.replace_lane	2
	local.get	21
	i32.const	36524
	i32.div_s
	i32x4.replace_lane	3
	i32x4.add
	local.get	18
	i32.const	-146096
	i32.div_s
	i32x4.splat
	local.get	19
	i32.const	-146096
	i32.div_s
	i32x4.replace_lane	1
	local.get	20
	i32.const	-146096
	i32.div_s
	i32x4.replace_lane	2
	local.get	21
	i32.const	-146096
	i32.div_s
	i32x4.replace_lane	3
	i32x4.add
	local.tee	15
	i32x4.extract_lane	0
	local.tee	18
	i32.const	-1460
	i32.div_s
	i32x4.splat
	local.get	15
	i32x4.extract_lane	1
	local.tee	19
	i32.const	-1460
	i32.div_s
	i32x4.replace_lane	1
	local.get	15
	i32x4.extract_lane	2
	local.tee	20
	i32.const	-1460
	i32.div_s
	i32x4.replace_lane	2
	local.get	15
	i32x4.extract_lane	3
	local.tee	21
	i32.const	-1460
	i32.div_s
	i32x4.replace_lane	3
	local.get	14
	i32x4.add
	local.get	18
	i32.const	36500
	i32.div_s
	i32x4.splat
	local.get	19
	i32.const	36500
	i32.div_s
	i32x4.replace_lane	1
	local.get	20
	i32.const	36500
	i32.div_s
	i32x4.replace_lane	2
	local.get	21
	i32.const	36500
	i32.div_s
	i32x4.replace_lane	3
	i32x4.add
	local.get	18
	i32.const	365
	i32.div_s
	i32x4.splat
	local.get	19
	i32.const	365
	i32.div_s
	i32x4.replace_lane	1
	local.get	20
	i32.const	365
	i32.div_s
	i32x4.replace_lane	2
	local.get	21
	i32.const	365
	i32.div_s
	i32x4.replace_lane	3
	local.tee	15
	v128.const	-365, -365, -365, -365
	i32x4.mul
	i32x4.add
	local.tee	16
	v128.const	5, 5, 5, 5
	i32x4.mul
	v128.const	2, 2, 2, 2
	i32x4.add
	local.tee	14
	i32x4.extract_lane	0
	i32.const	153
	i32.div_s
	i32x4.splat
	local.get	14
	i32x4.extract_lane	1
	i32.const	153
	i32.div_s
	i32x4.replace_lane	1
	local.get	14
	i32x4.extract_lane	2
	i32.const	153
	i32.div_s
	i32x4.replace_lane	2
	local.get	14
	i32x4.extract_lane	3
	i32.const	153
	i32.div_s
	i32x4.replace_lane	3
	v128.const	3, 3, 3, 3
	local.tee	14
	v128.const	-9, -9, -9, -9
	local.get	16
	v128.const	306, 306, 306, 306
	i32x4.lt_s
	v128.bitselect
	i32x4.add
	local.tee	16
	local.get	15
	local.get	17
	v128.const	400, 400, 400, 400
	i32x4.mul
	i32x4.add
	local.get	16
	local.get	14
	i32x4.lt_s
	i32x4.sub
	v128.const	12, 12, 12, 12
	local.tee	15
	i32x4.mul
	i32x4.add
	v128.const	-1, -1, -1, -1
	i32x4.add
	local.tee	14
	i32x4.extract_lane	0
	i32.const	12
	i32.div_s
	i32x4.splat
	local.get	14
	i32x4.extract_lane	1
	i32.const	12
	i32.div_s
	i32x4.replace_lane	1
	local.get	14
	i32x4.extract_lane	2
	i32.const	12
	i32.div_s
	i32x4.replace_lane	2
	local.get	14
	i32x4.extract_lane	3
	i32.const	12
	i32.div_s
	i32x4.replace_lane	3
	local.tee	16
	i32.const	2
	i32x4.shl
	local.get	14
	local.get	16
	local.get	15
	i32x4.mul
	i32x4.sub
	local.tee	14
	i32x4.extract_lane	0
	i32.extend8_s
	i32.const	3
	i32.div_s
	i8x16.splat
	local.get	14
	i32x4.extract_lane	1
	i32.extend8_s
	i32.const	3
	i32.div_s
	i8x16.replace_lane	1
	local.get	14
	i32x4.extract_lane	2
	i32.extend8_s
	i32.const	3
	i32.div_s
	i8x16.replace_lane	2
	local.get	14
	i32x4.extract_lane	3
	i32.extend8_s
	i32.const	3
	i32.div_s
	i8x16.replace_lane	3
	i16x8.extend_low_i8x16_s
	i32x4.extend_low_i16x8_s
	i32x4.add
	v128.store	0
	local.get	13
	i32.const	16
	i32.add 
	local.tee	13
	i32.const	256
	i32.ne  
	br_if   	0                               # 0: up to label2
# %bb.4:                                #   in Loop: Header=BB0_2 Depth=1
	end_loop
	local.get	5
	local.get	7
	i32.const	2
	i32.shl 
	i32.add 
	local.tee	13
	local.get	6
	v128.load	0
	v128.store	0:p2align=2
	local.get	4
	local.get	11
	i32.add 
	local.get	12
	i64.const	-1
	local.get	10
	local.get	9
	i32.const	63
	i32.gt_s
	i64.select
	i64.and 
	i64.store	0
	local.get	13
	i32.const	16
	i32.add 
	local.get	6
	v128.load	16
	v128.store	0:p2align=2
	local.get	13
	i32.const	32
	i32.add 
	local.get	6
	v128.load	32
	v128.store	0:p2align=2
	local.get	13
	i32.const	48
	i32.add 
	local.get	6
	v128.load	48
	v128.store	0:p2align=2
	local.get	13
	i32.const	64
	i32.add 
	local.get	6
	v128.load	64
	v128.store	0:p2align=2
	local.get	13
	i32.const	80
	i32.add 
	local.get	6
	v128.load	80
	v128.store	0:p2align=2
	local.get	13
	i32.const	96
	i32.add 
	local.get	6
	v128.load	96
	v128.store	0:p2align=2
	local.get	13
	i32.const	112
	i32.add 
	local.get	6
	v128.load	112
	v128.store	0:p2align=2
	local.get	13
	i32.const	128
	i32.add 
	local.get	6
	v128.load	128
	v128.store	0:p2align=2
	local.get	13
	i32.const	144
	i32.add 
	local.get	6
	v128.load	144
	v128.store	0:p2align=2
	local.get	13
	i32.const	160
	i32.add 
	local.get	6
	v128.load	160
	v128.store	0:p2align=2
	local.get	13
	i32.const	176
	i32.add 
	local.get	6
	v128.load	176
	v128.store	0:p2align=2
	local.get	13
	i32.const	192
	i32.add 
	local.get	6
	v128.load	192
	v128.store	0:p2align=2
	local.get	13
	i32.const	208
	i32.add 
	local.get	6
	v128.load	208
	v128.store	0:p2align=2
	local.get	13
	i32.const	224
	i32.add 
	local.get	6
	v128.load	224
	v128.store	0:p2align=2
	local.get	13
	i32.const	240
	i32.add 
	local.get	6
	v128.load	240
	v128.store	0:p2align=2
	local.get	0
	i32.const	256
	i32.add 
	local.set	0
	local.get	8
	i64.const	1
	i64.add 
	local.tee	8
	i32.wrap_i64
	i32.const	6
	i32.shl 
	local.tee	7
	local.get	2
	i32.lt_s
	br_if   	0                               # 0: up to label1
.LBB0_5:
	end_loop
	end_block                               # label0:
	local.get	6
	i32.const	256
	i32.add 
	global.set	__stack_pointer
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
