	.text
	.file	"grace-day.c"
	.globaltype	__stack_pointer, i32
	.functype	derpish (i32, i32, i32, i32, i32, i32, i32, i32) -> ()
	.section	.text.derpish,"",@
	.hidden	derpish                         # -- Begin function derpish
	.globl	derpish
	.type	derpish,@function
derpish:                                # @derpish
	.functype	derpish (i32, i32, i32, i32, i32, i32, i32, i32) -> ()
	.local  	i32, i32, i64, i32, i64, i64, i32, i32, v128, i32, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, i64, i64, i64
# %bb.0:
	global.get	__stack_pointer
	i32.const	256
	i32.sub 
	local.tee	8
	global.set	__stack_pointer
	block   	
	local.get	4
	i32.const	1
	i32.lt_s
	br_if   	0                               # 0: down to label0
# %bb.1:
	i32.const	0
	local.set	9
	i64.const	0
	local.set	10
.LBB0_2:                                # =>This Loop Header: Depth=1
                                        #     Child Loop BB0_3 Depth 2
                                        #     Child Loop BB0_5 Depth 2
	loop    	                                # label1:
	local.get	3
	local.get	10
	i32.wrap_i64
	i32.const	3
	i32.shl 
	local.tee	11
	i32.add 
	i64.load	0
	local.set	12
	local.get	1
	local.get	11
	i32.add 
	i64.load	0
	local.set	13
	local.get	2
	local.get	9
	i32.const	2
	i32.shl 
	local.tee	14
	i32.add 
	local.tee	15
	v128.load	240:p2align=2
	local.set	16
	local.get	0
	local.get	14
	i32.add 
	local.tee	17
	v128.load	240:p2align=2
	local.set	18
	local.get	15
	v128.load	224:p2align=2
	local.set	19
	local.get	17
	v128.load	224:p2align=2
	local.set	20
	local.get	15
	v128.load	208:p2align=2
	local.set	21
	local.get	17
	v128.load	208:p2align=2
	local.set	22
	local.get	15
	v128.load	192:p2align=2
	local.set	23
	local.get	17
	v128.load	192:p2align=2
	local.set	24
	local.get	15
	v128.load	176:p2align=2
	local.set	25
	local.get	17
	v128.load	176:p2align=2
	local.set	26
	local.get	15
	v128.load	160:p2align=2
	local.set	27
	local.get	17
	v128.load	160:p2align=2
	local.set	28
	local.get	15
	v128.load	144:p2align=2
	local.set	29
	local.get	17
	v128.load	144:p2align=2
	local.set	30
	local.get	15
	v128.load	128:p2align=2
	local.set	31
	local.get	17
	v128.load	128:p2align=2
	local.set	32
	local.get	15
	v128.load	112:p2align=2
	local.set	33
	local.get	17
	v128.load	112:p2align=2
	local.set	34
	local.get	15
	v128.load	96:p2align=2
	local.set	35
	local.get	17
	v128.load	96:p2align=2
	local.set	36
	local.get	15
	v128.load	80:p2align=2
	local.set	37
	local.get	17
	v128.load	80:p2align=2
	local.set	38
	local.get	15
	v128.load	64:p2align=2
	local.set	39
	local.get	17
	v128.load	64:p2align=2
	local.set	40
	local.get	15
	v128.load	48:p2align=2
	local.set	41
	local.get	17
	v128.load	48:p2align=2
	local.set	42
	local.get	15
	v128.load	32:p2align=2
	local.set	43
	local.get	17
	v128.load	32:p2align=2
	local.set	44
	local.get	15
	v128.load	16:p2align=2
	local.set	45
	local.get	17
	v128.load	16:p2align=2
	local.set	46
	local.get	8
	local.get	17
	v128.load	0:p2align=2
	local.get	17
	v128.load	0:p2align=2
	local.get	15
	v128.load	0:p2align=2
	i32x4.max_s
	i32x4.min_s
	v128.store	0
	local.get	8
	local.get	17
	v128.load	16:p2align=2
	local.get	46
	local.get	45
	i32x4.max_s
	i32x4.min_s
	v128.store	16
	local.get	8
	local.get	17
	v128.load	32:p2align=2
	local.get	44
	local.get	43
	i32x4.max_s
	i32x4.min_s
	v128.store	32
	local.get	8
	local.get	17
	v128.load	48:p2align=2
	local.get	42
	local.get	41
	i32x4.max_s
	i32x4.min_s
	v128.store	48
	local.get	8
	local.get	17
	v128.load	64:p2align=2
	local.get	40
	local.get	39
	i32x4.max_s
	i32x4.min_s
	v128.store	64
	local.get	8
	local.get	17
	v128.load	80:p2align=2
	local.get	38
	local.get	37
	i32x4.max_s
	i32x4.min_s
	v128.store	80
	local.get	8
	local.get	17
	v128.load	96:p2align=2
	local.get	36
	local.get	35
	i32x4.max_s
	i32x4.min_s
	v128.store	96
	local.get	8
	local.get	17
	v128.load	112:p2align=2
	local.get	34
	local.get	33
	i32x4.max_s
	i32x4.min_s
	v128.store	112
	local.get	8
	local.get	17
	v128.load	128:p2align=2
	local.get	32
	local.get	31
	i32x4.max_s
	i32x4.min_s
	v128.store	128
	local.get	8
	local.get	17
	v128.load	144:p2align=2
	local.get	30
	local.get	29
	i32x4.max_s
	i32x4.min_s
	v128.store	144
	local.get	8
	local.get	17
	v128.load	160:p2align=2
	local.get	28
	local.get	27
	i32x4.max_s
	i32x4.min_s
	v128.store	160
	local.get	8
	local.get	17
	v128.load	176:p2align=2
	local.get	26
	local.get	25
	i32x4.max_s
	i32x4.min_s
	v128.store	176
	local.get	8
	local.get	17
	v128.load	192:p2align=2
	local.get	24
	local.get	23
	i32x4.max_s
	i32x4.min_s
	v128.store	192
	local.get	8
	local.get	17
	v128.load	208:p2align=2
	local.get	22
	local.get	21
	i32x4.max_s
	i32x4.min_s
	v128.store	208
	local.get	8
	local.get	17
	v128.load	224:p2align=2
	local.get	20
	local.get	19
	i32x4.max_s
	i32x4.min_s
	v128.store	224
	local.get	8
	local.get	17
	v128.load	240:p2align=2
	local.get	18
	local.get	16
	i32x4.max_s
	i32x4.min_s
	v128.store	240
	i64.const	-1
	local.get	4
	local.get	9
	i32.sub 
	local.tee	15
	i64.extend_i32_u
	i64.shl 
	i64.const	-1
	i64.xor 
	local.set	47
	v128.const	0, 0
	local.set	19
	v128.const	0, 1
	local.set	16
	local.get	8
	local.set	17
	i64.const	64
	local.set	48
.LBB0_3:                                #   Parent Loop BB0_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	loop    	                                # label2:
	local.get	17
	i32.const	8
	i32.add 
	v128.load64_zero	0
	v128.const	-2147483648, -2147483648, -2147483648, -2147483648
	local.tee	20
	i32x4.ne
	local.get	16
	i8x16.shuffle	0, 1, 2, 3, 0, 1, 2, 3, 4, 5, 6, 7, 0, 1, 2, 3
	v128.const	1, 1
	local.tee	18
	v128.and
	local.tee	21
	i64x2.extract_lane	0
	local.get	16
	v128.const	2, 2
	local.tee	22
	i64x2.add
	local.tee	23
	i64x2.extract_lane	0
	i64.shl 
	i64x2.splat
	local.get	21
	i64x2.extract_lane	1
	local.get	23
	i64x2.extract_lane	1
	i64.shl 
	i64x2.replace_lane	1
	local.get	17
	v128.load	0
	local.get	20
	i32x4.ne
	local.get	16
	i8x16.shuffle	0, 1, 2, 3, 0, 1, 2, 3, 4, 5, 6, 7, 0, 1, 2, 3
	local.get	18
	v128.and
	local.tee	20
	i64x2.extract_lane	0
	local.get	16
	i64x2.extract_lane	0
	i64.shl 
	i64x2.splat
	local.get	20
	i64x2.extract_lane	1
	local.get	16
	i64x2.extract_lane	1
	i64.shl 
	i64x2.replace_lane	1
	local.get	19
	v128.or
	v128.or
	local.set	19
	local.get	17
	i32.const	16
	i32.add 
	local.set	17
	local.get	16
	v128.const	4, 4
	local.tee	20
	i64x2.add
	local.set	16
	local.get	48
	i64.const	-4
	i64.add 
	local.tee	48
	i64.const	0
	i64.ne  
	br_if   	0                               # 0: up to label2
# %bb.4:                                #   in Loop: Header=BB0_2 Depth=1
	end_loop
	local.get	19
	local.get	19
	local.get	16
	i8x16.shuffle	8, 9, 10, 11, 12, 13, 14, 15, 0, 1, 2, 3, 4, 5, 6, 7
	v128.or
	i64x2.extract_lane	0
	local.set	49
	v128.const	0, 0
	local.set	19
	v128.const	0, 1
	local.set	16
	local.get	8
	local.set	17
	i64.const	64
	local.set	48
.LBB0_5:                                #   Parent Loop BB0_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	loop    	                                # label3:
	local.get	17
	i32.const	8
	i32.add 
	v128.load64_zero	0
	v128.const	-719162, -719162, -719162, -719162
	local.tee	21
	i32x4.gt_s
	local.get	16
	i8x16.shuffle	0, 1, 2, 3, 0, 1, 2, 3, 4, 5, 6, 7, 0, 1, 2, 3
	local.get	18
	v128.and
	local.tee	23
	i64x2.extract_lane	0
	local.get	16
	local.get	22
	i64x2.add
	local.tee	24
	i64x2.extract_lane	0
	i64.shl 
	i64x2.splat
	local.get	23
	i64x2.extract_lane	1
	local.get	24
	i64x2.extract_lane	1
	i64.shl 
	i64x2.replace_lane	1
	local.get	17
	v128.load	0
	local.get	21
	i32x4.gt_s
	local.get	16
	i8x16.shuffle	0, 1, 2, 3, 0, 1, 2, 3, 4, 5, 6, 7, 0, 1, 2, 3
	local.get	18
	v128.and
	local.tee	21
	i64x2.extract_lane	0
	local.get	16
	i64x2.extract_lane	0
	i64.shl 
	i64x2.splat
	local.get	21
	i64x2.extract_lane	1
	local.get	16
	i64x2.extract_lane	1
	i64.shl 
	i64x2.replace_lane	1
	local.get	19
	v128.or
	v128.or
	local.set	19
	local.get	17
	i32.const	16
	i32.add 
	local.set	17
	local.get	16
	local.get	20
	i64x2.add
	local.set	16
	local.get	48
	i64.const	-4
	i64.add 
	local.tee	48
	i64.const	0
	i64.ne  
	br_if   	0                               # 0: up to label3
# %bb.6:                                #   in Loop: Header=BB0_2 Depth=1
	end_loop
	local.get	7
	local.get	14
	i32.add 
	local.tee	17
	local.get	8
	v128.load	0
	v128.const	-1, -1, -1, -1
	local.tee	16
	i32x4.add
	v128.store	0:p2align=2
	local.get	17
	i32.const	16
	i32.add 
	local.get	8
	v128.load	16
	local.get	16
	i32x4.add
	v128.store	0:p2align=2
	local.get	6
	local.get	11
	i32.add 
	local.get	13
	i64.const	-1
	local.get	47
	local.get	15
	i32.const	63
	i32.gt_s
	i64.select
	i64.and 
	local.get	12
	i64.and 
	local.get	49
	i64.and 
	local.get	19
	local.get	19
	local.get	16
	i8x16.shuffle	8, 9, 10, 11, 12, 13, 14, 15, 0, 1, 2, 3, 4, 5, 6, 7
	v128.or
	i64x2.extract_lane	0
	i64.and 
	i64.store	0
	local.get	8
	v128.load	32
	local.set	18
	local.get	8
	v128.load	48
	local.set	19
	local.get	8
	v128.load	64
	local.set	20
	local.get	8
	v128.load	80
	local.set	21
	local.get	8
	v128.load	96
	local.set	22
	local.get	8
	v128.load	112
	local.set	23
	local.get	8
	v128.load	128
	local.set	24
	local.get	8
	v128.load	144
	local.set	25
	local.get	8
	v128.load	160
	local.set	26
	local.get	8
	v128.load	176
	local.set	27
	local.get	8
	v128.load	192
	local.set	28
	local.get	8
	v128.load	208
	local.set	29
	local.get	8
	v128.load	224
	local.set	30
	local.get	17
	i32.const	240
	i32.add 
	local.get	8
	v128.load	240
	local.get	16
	i32x4.add
	v128.store	0:p2align=2
	local.get	17
	i32.const	224
	i32.add 
	local.get	30
	local.get	16
	i32x4.add
	v128.store	0:p2align=2
	local.get	17
	i32.const	208
	i32.add 
	local.get	29
	local.get	16
	i32x4.add
	v128.store	0:p2align=2
	local.get	17
	i32.const	192
	i32.add 
	local.get	28
	local.get	16
	i32x4.add
	v128.store	0:p2align=2
	local.get	17
	i32.const	176
	i32.add 
	local.get	27
	local.get	16
	i32x4.add
	v128.store	0:p2align=2
	local.get	17
	i32.const	160
	i32.add 
	local.get	26
	local.get	16
	i32x4.add
	v128.store	0:p2align=2
	local.get	17
	i32.const	144
	i32.add 
	local.get	25
	local.get	16
	i32x4.add
	v128.store	0:p2align=2
	local.get	17
	i32.const	128
	i32.add 
	local.get	24
	local.get	16
	i32x4.add
	v128.store	0:p2align=2
	local.get	17
	i32.const	112
	i32.add 
	local.get	23
	local.get	16
	i32x4.add
	v128.store	0:p2align=2
	local.get	17
	i32.const	96
	i32.add 
	local.get	22
	local.get	16
	i32x4.add
	v128.store	0:p2align=2
	local.get	17
	i32.const	80
	i32.add 
	local.get	21
	local.get	16
	i32x4.add
	v128.store	0:p2align=2
	local.get	17
	i32.const	64
	i32.add 
	local.get	20
	local.get	16
	i32x4.add
	v128.store	0:p2align=2
	local.get	17
	i32.const	48
	i32.add 
	local.get	19
	local.get	16
	i32x4.add
	v128.store	0:p2align=2
	local.get	17
	i32.const	32
	i32.add 
	local.get	18
	local.get	16
	i32x4.add
	v128.store	0:p2align=2
	local.get	10
	i64.const	1
	i64.add 
	local.tee	10
	i32.wrap_i64
	i32.const	6
	i32.shl 
	local.tee	9
	local.get	4
	i32.lt_s
	br_if   	0                               # 0: up to label1
.LBB0_7:
	end_loop
	end_block                               # label0:
	local.get	8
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
