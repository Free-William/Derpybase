	.text
	.file	"action-roll.c"
	.globaltype	__stack_pointer, i32
	.functype	derpish (i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32) -> ()
	.section	.text.derpish,"",@
	.hidden	derpish                         # -- Begin function derpish
	.globl	derpish
	.type	derpish,@function
derpish:                                # @derpish
	.functype	derpish (i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32, i32) -> ()
	.local  	i32, v128, v128, i32, i32, i32, i32, i32, i64, i32, i32, i32, i32, i32, i64, i32, i64, i64, i64, i32, i64, i64, i32, i32, i64, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128, v128
# %bb.0:
	global.get	__stack_pointer
	i32.const	1792
	i32.sub 
	local.tee	14
	global.set	__stack_pointer
	block   	
	local.get	10
	i32.const	1
	i32.lt_s
	br_if   	0                               # 0: down to label0
# %bb.1:
	local.get	14
	i32.const	512
	i32.add 
	i32x4.splat
	local.set	15
	local.get	14
	i32.const	256
	i32.add 
	i32x4.splat
	local.set	16
	local.get	8
	local.set	17
	local.get	6
	local.set	18
	local.get	4
	local.set	19
	local.get	0
	local.set	20
	local.get	2
	local.set	21
	i64.const	0
	local.set	22
	i32.const	0
	local.set	23
.LBB0_2:                                # =>This Loop Header: Depth=1
                                        #     Child Loop BB0_3 Depth 2
                                        #     Child Loop BB0_5 Depth 2
                                        #     Child Loop BB0_7 Depth 2
                                        #     Child Loop BB0_9 Depth 2
                                        #     Child Loop BB0_11 Depth 2
                                        #     Child Loop BB0_13 Depth 2
                                        #     Child Loop BB0_15 Depth 2
                                        #     Child Loop BB0_17 Depth 2
                                        #     Child Loop BB0_19 Depth 2
	loop    	                                # label1:
	local.get	2
	local.get	23
	i32.const	2
	i32.shl 
	local.tee	24
	i32.add 
	local.set	25
	local.get	0
	local.get	24
	i32.add 
	local.set	26
	i64.const	-1
	local.get	10
	local.get	23
	i32.sub 
	local.tee	27
	i64.extend_i32_u
	i64.shl 
	i64.const	-1
	i64.xor 
	local.set	28
	local.get	5
	local.get	22
	i32.wrap_i64
	i32.const	3
	i32.shl 
	local.tee	29
	i32.add 
	i64.load	0
	local.set	30
	local.get	3
	local.get	29
	i32.add 
	i64.load	0
	local.set	31
	local.get	1
	local.get	29
	i32.add 
	i64.load	0
	local.set	32
	local.get	20
	local.set	23
	local.get	21
	local.set	33
	i64.const	0
	local.set	34
	i64.const	0
	local.set	35
.LBB0_3:                                #   Parent Loop BB0_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	loop    	                                # label2:
	local.get	33
	i32.const	4
	i32.add 
	i32.load	0
	local.tee	36
	i32.const	0
	i32.lt_s
	local.get	23
	i32.const	4
	i32.add 
	i32.load	0
	local.tee	37
	local.get	36
	i32.add 
	local.get	37
	i32.lt_s
	i32.xor 
	i32.const	1
	i32.xor 
	i64.extend_i32_u
	local.get	34
	i64.const	1
	i64.add 
	i64.shl 
	local.get	33
	i32.load	0
	local.tee	36
	i32.const	0
	i32.lt_s
	local.get	23
	i32.load	0
	local.tee	37
	local.get	36
	i32.add 
	local.get	37
	i32.lt_s
	i32.xor 
	i32.const	1
	i32.xor 
	i64.extend_i32_u
	local.get	34
	i64.shl 
	local.get	35
	i64.or  
	i64.or  
	local.set	35
	local.get	23
	i32.const	8
	i32.add 
	local.set	23
	local.get	33
	i32.const	8
	i32.add 
	local.set	33
	local.get	34
	i64.const	2
	i64.add 
	local.tee	34
	i64.const	64
	i64.ne  
	br_if   	0                               # 0: up to label2
# %bb.4:                                #   in Loop: Header=BB0_2 Depth=1
	end_loop
	local.get	14
	local.get	25
	v128.load	0:p2align=2
	local.get	26
	v128.load	0:p2align=2
	i32x4.add
	v128.store	1536
	local.get	14
	local.get	25
	v128.load	16:p2align=2
	local.get	26
	v128.load	16:p2align=2
	i32x4.add
	v128.store	1552
	local.get	14
	local.get	25
	v128.load	32:p2align=2
	local.get	26
	v128.load	32:p2align=2
	i32x4.add
	v128.store	1568
	local.get	14
	local.get	25
	v128.load	48:p2align=2
	local.get	26
	v128.load	48:p2align=2
	i32x4.add
	v128.store	1584
	local.get	14
	local.get	25
	v128.load	64:p2align=2
	local.get	26
	v128.load	64:p2align=2
	i32x4.add
	v128.store	1600
	local.get	14
	local.get	25
	v128.load	80:p2align=2
	local.get	26
	v128.load	80:p2align=2
	i32x4.add
	v128.store	1616
	local.get	14
	local.get	25
	v128.load	96:p2align=2
	local.get	26
	v128.load	96:p2align=2
	i32x4.add
	v128.store	1632
	local.get	14
	local.get	25
	v128.load	112:p2align=2
	local.get	26
	v128.load	112:p2align=2
	i32x4.add
	v128.store	1648
	local.get	14
	local.get	25
	v128.load	128:p2align=2
	local.get	26
	v128.load	128:p2align=2
	i32x4.add
	v128.store	1664
	local.get	14
	local.get	25
	v128.load	144:p2align=2
	local.get	26
	v128.load	144:p2align=2
	i32x4.add
	v128.store	1680
	local.get	14
	local.get	25
	v128.load	160:p2align=2
	local.get	26
	v128.load	160:p2align=2
	i32x4.add
	v128.store	1696
	local.get	14
	local.get	25
	v128.load	176:p2align=2
	local.get	26
	v128.load	176:p2align=2
	i32x4.add
	v128.store	1712
	local.get	14
	local.get	25
	v128.load	192:p2align=2
	local.get	26
	v128.load	192:p2align=2
	i32x4.add
	v128.store	1728
	local.get	14
	local.get	25
	v128.load	208:p2align=2
	local.get	26
	v128.load	208:p2align=2
	i32x4.add
	v128.store	1744
	local.get	14
	local.get	25
	v128.load	224:p2align=2
	local.get	26
	v128.load	224:p2align=2
	i32x4.add
	v128.store	1760
	local.get	14
	local.get	25
	v128.load	240:p2align=2
	local.get	26
	v128.load	240:p2align=2
	i32x4.add
	v128.store	1776
	i64.const	-1
	local.get	28
	local.get	27
	i32.const	63
	i32.gt_s
	i64.select
	local.set	38
	local.get	4
	local.get	24
	i32.add 
	local.set	26
	i64.const	0
	local.set	34
	i32.const	0
	local.set	23
	i64.const	0
	local.set	28
.LBB0_5:                                #   Parent Loop BB0_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	loop    	                                # label3:
	local.get	19
	local.get	23
	i32.add 
	local.tee	33
	i32.const	4
	i32.add 
	i32.load	0
	local.tee	36
	i32.const	0
	i32.lt_s
	local.get	14
	i32.const	1536
	i32.add 
	local.get	23
	i32.add 
	local.tee	37
	i32.const	4
	i32.add 
	i32.load	0
	local.tee	25
	local.get	36
	i32.add 
	local.get	25
	i32.lt_s
	i32.xor 
	i32.const	1
	i32.xor 
	i64.extend_i32_u
	local.get	34
	i64.const	1
	i64.add 
	i64.shl 
	local.get	33
	i32.load	0
	local.tee	33
	i32.const	0
	i32.lt_s
	local.get	37
	i32.load	0
	local.tee	36
	local.get	33
	i32.add 
	local.get	36
	i32.lt_s
	i32.xor 
	i32.const	1
	i32.xor 
	i64.extend_i32_u
	local.get	34
	i64.shl 
	local.get	28
	i64.or  
	i64.or  
	local.set	28
	local.get	23
	i32.const	8
	i32.add 
	local.set	23
	local.get	34
	i64.const	2
	i64.add 
	local.tee	34
	i64.const	64
	i64.ne  
	br_if   	0                               # 0: up to label3
# %bb.6:                                #   in Loop: Header=BB0_2 Depth=1
	end_loop
	local.get	26
	v128.load	0:p2align=2
	local.set	39
	local.get	26
	v128.load	16:p2align=2
	local.set	40
	local.get	26
	v128.load	32:p2align=2
	local.set	41
	local.get	26
	v128.load	48:p2align=2
	local.set	42
	local.get	26
	v128.load	64:p2align=2
	local.set	43
	local.get	26
	v128.load	80:p2align=2
	local.set	44
	local.get	26
	v128.load	96:p2align=2
	local.set	45
	local.get	26
	v128.load	112:p2align=2
	local.set	46
	local.get	26
	v128.load	128:p2align=2
	local.set	47
	local.get	26
	v128.load	144:p2align=2
	local.set	48
	local.get	26
	v128.load	160:p2align=2
	local.set	49
	local.get	26
	v128.load	176:p2align=2
	local.set	50
	local.get	26
	v128.load	192:p2align=2
	local.set	51
	local.get	26
	v128.load	208:p2align=2
	local.set	52
	local.get	26
	v128.load	224:p2align=2
	local.set	53
	local.get	14
	v128.load	1536
	local.set	54
	local.get	14
	v128.load	1552
	local.set	55
	local.get	14
	v128.load	1568
	local.set	56
	local.get	14
	v128.load	1584
	local.set	57
	local.get	14
	v128.load	1600
	local.set	58
	local.get	14
	v128.load	1616
	local.set	59
	local.get	14
	v128.load	1632
	local.set	60
	local.get	14
	v128.load	1648
	local.set	61
	local.get	14
	v128.load	1664
	local.set	62
	local.get	14
	v128.load	1680
	local.set	63
	local.get	14
	v128.load	1696
	local.set	64
	local.get	14
	v128.load	1712
	local.set	65
	local.get	14
	v128.load	1728
	local.set	66
	local.get	14
	v128.load	1744
	local.set	67
	local.get	14
	v128.load	1760
	local.set	68
	local.get	14
	local.get	26
	v128.load	240:p2align=2
	local.get	14
	v128.load	1776
	i32x4.add
	v128.const	10, 10, 10, 10
	local.tee	69
	i32x4.min_s
	v128.store	1520
	local.get	14
	local.get	53
	local.get	68
	i32x4.add
	local.get	69
	i32x4.min_s
	v128.store	1504
	local.get	14
	local.get	52
	local.get	67
	i32x4.add
	local.get	69
	i32x4.min_s
	v128.store	1488
	local.get	14
	local.get	51
	local.get	66
	i32x4.add
	local.get	69
	i32x4.min_s
	v128.store	1472
	local.get	14
	local.get	50
	local.get	65
	i32x4.add
	local.get	69
	i32x4.min_s
	v128.store	1456
	local.get	14
	local.get	49
	local.get	64
	i32x4.add
	local.get	69
	i32x4.min_s
	v128.store	1440
	local.get	14
	local.get	48
	local.get	63
	i32x4.add
	local.get	69
	i32x4.min_s
	v128.store	1424
	local.get	14
	local.get	47
	local.get	62
	i32x4.add
	local.get	69
	i32x4.min_s
	v128.store	1408
	local.get	14
	local.get	46
	local.get	61
	i32x4.add
	local.get	69
	i32x4.min_s
	v128.store	1392
	local.get	14
	local.get	45
	local.get	60
	i32x4.add
	local.get	69
	i32x4.min_s
	v128.store	1376
	local.get	14
	local.get	44
	local.get	59
	i32x4.add
	local.get	69
	i32x4.min_s
	v128.store	1360
	local.get	14
	local.get	43
	local.get	58
	i32x4.add
	local.get	69
	i32x4.min_s
	v128.store	1344
	local.get	14
	local.get	42
	local.get	57
	i32x4.add
	local.get	69
	i32x4.min_s
	v128.store	1328
	local.get	14
	local.get	41
	local.get	56
	i32x4.add
	local.get	69
	i32x4.min_s
	v128.store	1312
	local.get	14
	local.get	40
	local.get	55
	i32x4.add
	local.get	69
	i32x4.min_s
	v128.store	1296
	local.get	14
	local.get	39
	local.get	54
	i32x4.add
	local.get	69
	i32x4.min_s
	v128.store	1280
	local.get	6
	local.get	24
	i32.add 
	local.set	33
	local.get	32
	local.get	31
	i64.and 
	local.get	30
	i64.and 
	local.get	38
	i64.and 
	local.get	35
	i64.and 
	local.set	35
	local.get	9
	local.get	29
	i32.add 
	i64.load	0
	local.set	32
	local.get	7
	local.get	29
	i32.add 
	i64.load	0
	local.set	31
	v128.const	0, 0
	local.set	43
	v128.const	0, 1
	local.set	40
	i64.const	64
	local.set	34
	local.get	18
	local.set	23
.LBB0_7:                                #   Parent Loop BB0_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	loop    	                                # label4:
	local.get	23
	i32.const	8
	i32.add 
	v128.load64_zero	0:p2align=2
	v128.const	2147483647, 2147483647, 2147483647, 2147483647
	local.tee	41
	i32x4.ne
	local.get	69
	i8x16.shuffle	0, 1, 2, 3, 0, 1, 2, 3, 4, 5, 6, 7, 0, 1, 2, 3
	v128.const	1, 1
	local.tee	69
	v128.and
	local.tee	39
	i64x2.extract_lane	0
	local.get	40
	v128.const	2, 2
	local.tee	42
	i64x2.add
	local.tee	44
	i64x2.extract_lane	0
	i64.shl 
	i64x2.splat
	local.get	39
	i64x2.extract_lane	1
	local.get	44
	i64x2.extract_lane	1
	i64.shl 
	i64x2.replace_lane	1
	local.get	23
	v128.load64_zero	0:p2align=2
	local.get	41
	i32x4.ne
	local.get	69
	i8x16.shuffle	0, 1, 2, 3, 0, 1, 2, 3, 4, 5, 6, 7, 0, 1, 2, 3
	local.get	69
	v128.and
	local.tee	39
	i64x2.extract_lane	0
	local.get	40
	i64x2.extract_lane	0
	i64.shl 
	i64x2.splat
	local.get	39
	i64x2.extract_lane	1
	local.get	40
	i64x2.extract_lane	1
	i64.shl 
	i64x2.replace_lane	1
	local.get	43
	v128.or
	v128.or
	local.set	43
	local.get	23
	i32.const	16
	i32.add 
	local.set	23
	local.get	40
	v128.const	4, 4
	local.tee	39
	i64x2.add
	local.set	40
	local.get	34
	i64.const	-4
	i64.add 
	local.tee	34
	i64.const	0
	i64.ne  
	br_if   	0                               # 0: up to label4
# %bb.8:                                #   in Loop: Header=BB0_2 Depth=1
	end_loop
	local.get	14
	local.get	33
	v128.load	0:p2align=2
	v128.const	1, 1, 1, 1
	local.tee	46
	i32x4.add
	v128.store	1024
	local.get	14
	local.get	33
	v128.load	16:p2align=2
	local.get	46
	i32x4.add
	v128.store	1040
	local.get	14
	local.get	33
	v128.load	32:p2align=2
	local.get	46
	i32x4.add
	v128.store	1056
	local.get	14
	local.get	33
	v128.load	48:p2align=2
	local.get	46
	i32x4.add
	v128.store	1072
	local.get	14
	local.get	33
	v128.load	64:p2align=2
	local.get	46
	i32x4.add
	v128.store	1088
	local.get	14
	local.get	33
	v128.load	80:p2align=2
	local.get	46
	i32x4.add
	v128.store	1104
	local.get	14
	local.get	33
	v128.load	96:p2align=2
	local.get	46
	i32x4.add
	v128.store	1120
	local.get	14
	local.get	33
	v128.load	112:p2align=2
	local.get	46
	i32x4.add
	v128.store	1136
	local.get	14
	local.get	33
	v128.load	128:p2align=2
	local.get	46
	i32x4.add
	v128.store	1152
	local.get	14
	local.get	33
	v128.load	144:p2align=2
	local.get	46
	i32x4.add
	v128.store	1168
	local.get	14
	local.get	33
	v128.load	160:p2align=2
	local.get	46
	i32x4.add
	v128.store	1184
	local.get	14
	local.get	33
	v128.load	176:p2align=2
	local.get	46
	i32x4.add
	v128.store	1200
	local.get	14
	local.get	33
	v128.load	192:p2align=2
	local.get	46
	i32x4.add
	v128.store	1216
	local.get	14
	local.get	33
	v128.load	208:p2align=2
	local.get	46
	i32x4.add
	v128.store	1232
	local.get	14
	local.get	33
	v128.load	224:p2align=2
	local.get	46
	i32x4.add
	v128.store	1248
	local.get	14
	local.get	33
	v128.load	240:p2align=2
	local.get	46
	i32x4.add
	v128.store	1264
	local.get	35
	local.get	28
	i64.and 
	local.set	30
	local.get	8
	local.get	24
	i32.add 
	local.set	33
	local.get	43
	local.get	43
	local.get	69
	i8x16.shuffle	8, 9, 10, 11, 12, 13, 14, 15, 0, 1, 2, 3, 4, 5, 6, 7
	v128.or
	i64x2.extract_lane	0
	local.set	35
	v128.const	0, 0
	local.set	43
	v128.const	0, 1
	local.set	40
	i64.const	64
	local.set	34
	local.get	17
	local.set	23
.LBB0_9:                                #   Parent Loop BB0_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	loop    	                                # label5:
	local.get	23
	i32.const	8
	i32.add 
	v128.load64_zero	0:p2align=2
	local.get	41
	i32x4.ne
	local.get	69
	i8x16.shuffle	0, 1, 2, 3, 0, 1, 2, 3, 4, 5, 6, 7, 0, 1, 2, 3
	local.get	69
	v128.and
	local.tee	44
	i64x2.extract_lane	0
	local.get	40
	local.get	42
	i64x2.add
	local.tee	45
	i64x2.extract_lane	0
	i64.shl 
	i64x2.splat
	local.get	44
	i64x2.extract_lane	1
	local.get	45
	i64x2.extract_lane	1
	i64.shl 
	i64x2.replace_lane	1
	local.get	23
	v128.load64_zero	0:p2align=2
	local.get	41
	i32x4.ne
	local.get	69
	i8x16.shuffle	0, 1, 2, 3, 0, 1, 2, 3, 4, 5, 6, 7, 0, 1, 2, 3
	local.get	69
	v128.and
	local.tee	44
	i64x2.extract_lane	0
	local.get	40
	i64x2.extract_lane	0
	i64.shl 
	i64x2.splat
	local.get	44
	i64x2.extract_lane	1
	local.get	40
	i64x2.extract_lane	1
	i64.shl 
	i64x2.replace_lane	1
	local.get	43
	v128.or
	v128.or
	local.set	43
	local.get	23
	i32.const	16
	i32.add 
	local.set	23
	local.get	40
	local.get	39
	i64x2.add
	local.set	40
	local.get	34
	i64.const	-4
	i64.add 
	local.tee	34
	i64.const	0
	i64.ne  
	br_if   	0                               # 0: up to label5
# %bb.10:                               #   in Loop: Header=BB0_2 Depth=1
	end_loop
	local.get	14
	local.get	33
	v128.load	0:p2align=2
	local.get	46
	i32x4.add
	v128.store	768
	local.get	14
	local.get	33
	v128.load	16:p2align=2
	local.get	46
	i32x4.add
	v128.store	784
	local.get	14
	local.get	33
	v128.load	32:p2align=2
	local.get	46
	i32x4.add
	v128.store	800
	local.get	14
	local.get	33
	v128.load	48:p2align=2
	local.get	46
	i32x4.add
	v128.store	816
	local.get	14
	local.get	33
	v128.load	64:p2align=2
	local.get	46
	i32x4.add
	v128.store	832
	local.get	14
	local.get	33
	v128.load	80:p2align=2
	local.get	46
	i32x4.add
	v128.store	848
	local.get	14
	local.get	33
	v128.load	96:p2align=2
	local.get	46
	i32x4.add
	v128.store	864
	local.get	14
	local.get	33
	v128.load	112:p2align=2
	local.get	46
	i32x4.add
	v128.store	880
	local.get	14
	local.get	33
	v128.load	128:p2align=2
	local.get	46
	i32x4.add
	v128.store	896
	local.get	14
	local.get	33
	v128.load	144:p2align=2
	local.get	46
	i32x4.add
	v128.store	912
	local.get	14
	local.get	33
	v128.load	160:p2align=2
	local.get	46
	i32x4.add
	v128.store	928
	local.get	14
	local.get	33
	v128.load	176:p2align=2
	local.get	46
	i32x4.add
	v128.store	944
	local.get	14
	local.get	33
	v128.load	192:p2align=2
	local.get	46
	i32x4.add
	v128.store	960
	local.get	14
	local.get	33
	v128.load	208:p2align=2
	local.get	46
	i32x4.add
	v128.store	976
	local.get	14
	local.get	33
	v128.load	224:p2align=2
	local.get	46
	i32x4.add
	v128.store	992
	local.get	14
	local.get	33
	v128.load	240:p2align=2
	local.get	46
	i32x4.add
	v128.store	1008
	local.get	31
	local.get	35
	i64.and 
	local.set	31
	local.get	43
	local.get	43
	local.get	69
	i8x16.shuffle	8, 9, 10, 11, 12, 13, 14, 15, 0, 1, 2, 3, 4, 5, 6, 7
	v128.or
	i64x2.extract_lane	0
	local.set	35
	v128.const	0, 0
	local.set	41
	v128.const	0, 1
	local.set	40
	i64.const	64
	local.set	34
	i32.const	0
	local.set	23
.LBB0_11:                               #   Parent Loop BB0_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	loop    	                                # label6:
	local.get	14
	i32.const	1280
	i32.add 
	local.get	23
	i32.add 
	v128.load64_zero	0
	local.get	14
	i32.const	1024
	i32.add 
	local.get	23
	i32.add 
	v128.load64_zero	0
	i32x4.ge_s
	local.get	69
	i8x16.shuffle	0, 1, 2, 3, 0, 1, 2, 3, 4, 5, 6, 7, 0, 1, 2, 3
	local.get	69
	v128.and
	local.tee	43
	i64x2.extract_lane	0
	local.get	40
	i64x2.extract_lane	0
	i64.shl 
	i64x2.splat
	local.get	43
	i64x2.extract_lane	1
	local.get	40
	i64x2.extract_lane	1
	i64.shl 
	i64x2.replace_lane	1
	local.get	41
	v128.or
	local.set	41
	local.get	23
	i32.const	8
	i32.add 
	local.set	23
	local.get	40
	local.get	42
	i64x2.add
	local.set	40
	local.get	34
	i64.const	-2
	i64.add 
	local.tee	34
	i64.const	0
	i64.ne  
	br_if   	0                               # 0: up to label6
# %bb.12:                               #   in Loop: Header=BB0_2 Depth=1
	end_loop
	local.get	41
	local.get	41
	local.get	69
	i8x16.shuffle	8, 9, 10, 11, 12, 13, 14, 15, 0, 1, 2, 3, 4, 5, 6, 7
	v128.or
	i64x2.extract_lane	0
	local.set	38
	v128.const	0, 0
	local.set	41
	v128.const	0, 1
	local.set	40
	i64.const	64
	local.set	34
	i32.const	0
	local.set	23
.LBB0_13:                               #   Parent Loop BB0_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	loop    	                                # label7:
	local.get	14
	i32.const	1280
	i32.add 
	local.get	23
	i32.add 
	v128.load64_zero	0
	local.get	14
	i32.const	768
	i32.add 
	local.get	23
	i32.add 
	v128.load64_zero	0
	i32x4.ge_s
	local.get	69
	i8x16.shuffle	0, 1, 2, 3, 0, 1, 2, 3, 4, 5, 6, 7, 0, 1, 2, 3
	local.get	69
	v128.and
	local.tee	43
	i64x2.extract_lane	0
	local.get	40
	i64x2.extract_lane	0
	i64.shl 
	i64x2.splat
	local.get	43
	i64x2.extract_lane	1
	local.get	40
	i64x2.extract_lane	1
	i64.shl 
	i64x2.replace_lane	1
	local.get	41
	v128.or
	local.set	41
	local.get	23
	i32.const	8
	i32.add 
	local.set	23
	local.get	40
	local.get	42
	i64x2.add
	local.set	40
	local.get	34
	i64.const	-2
	i64.add 
	local.tee	34
	i64.const	0
	i64.ne  
	br_if   	0                               # 0: up to label7
# %bb.14:                               #   in Loop: Header=BB0_2 Depth=1
	end_loop
	local.get	30
	local.get	41
	local.get	41
	local.get	69
	i8x16.shuffle	8, 9, 10, 11, 12, 13, 14, 15, 0, 1, 2, 3, 4, 5, 6, 7
	v128.or
	i64x2.extract_lane	0
	i64.and 
	local.get	32
	local.get	35
	i64.and 
	local.tee	32
	i64.and 
	i64x2.splat
	local.set	43
	v128.const	2, 3
	local.set	41
	v128.const	0, 1
	local.set	42
	i64.const	64
	local.set	28
	local.get	14
	i32.const	512
	i32.add 
	local.set	23
.LBB0_15:                               #   Parent Loop BB0_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	loop    	                                # label8:
	local.get	23
	v128.const	3, 3, 3, 3
	local.tee	44
	v128.const	2, 2, 2, 2
	local.get	43
	i64x2.extract_lane	0
	local.tee	34
	local.get	42
	i64x2.extract_lane	0
	i64.shr_u
	i64x2.splat
	local.get	43
	i64x2.extract_lane	1
	local.tee	35
	local.get	42
	i64x2.extract_lane	1
	i64.shr_u
	i64x2.replace_lane	1
	local.get	69
	v128.and
	v128.const	0, 0
	local.tee	40
	i64x2.eq
	local.get	34
	local.get	41
	i64x2.extract_lane	0
	i64.shr_u
	i64x2.splat
	local.get	35
	local.get	41
	i64x2.extract_lane	1
	i64.shr_u
	i64x2.replace_lane	1
	local.get	69
	v128.and
	local.get	40
	i64x2.eq
	i8x16.shuffle	0, 1, 2, 3, 8, 9, 10, 11, 16, 17, 18, 19, 24, 25, 26, 27
	v128.bitselect
	v128.store	0
	local.get	42
	local.get	39
	i64x2.add
	local.set	42
	local.get	23
	i32.const	16
	i32.add 
	local.set	23
	local.get	41
	local.get	39
	i64x2.add
	local.set	41
	local.get	28
	i64.const	-4
	i64.add 
	local.tee	28
	i64.const	0
	i64.ne  
	br_if   	0                               # 0: up to label8
# %bb.16:                               #   in Loop: Header=BB0_2 Depth=1
	end_loop
	v128.const	2, 3
	local.set	41
	v128.const	0, 1
	local.set	42
	i64.const	64
	local.set	28
	local.get	14
	i32.const	256
	i32.add 
	local.set	23
.LBB0_17:                               #   Parent Loop BB0_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	loop    	                                # label9:
	local.get	23
	v128.const	4, 4, 4, 4
	local.get	44
	local.get	34
	local.get	42
	i64x2.extract_lane	0
	i64.shr_u
	i64x2.splat
	local.get	35
	local.get	42
	i64x2.extract_lane	1
	i64.shr_u
	i64x2.replace_lane	1
	local.get	69
	v128.and
	local.get	40
	i64x2.eq
	local.get	34
	local.get	41
	i64x2.extract_lane	0
	i64.shr_u
	i64x2.splat
	local.get	35
	local.get	41
	i64x2.extract_lane	1
	i64.shr_u
	i64x2.replace_lane	1
	local.get	69
	v128.and
	local.get	40
	i64x2.eq
	i8x16.shuffle	0, 1, 2, 3, 8, 9, 10, 11, 16, 17, 18, 19, 24, 25, 26, 27
	v128.bitselect
	v128.store	0
	local.get	42
	local.get	39
	i64x2.add
	local.set	42
	local.get	23
	i32.const	16
	i32.add 
	local.set	23
	local.get	41
	local.get	39
	i64x2.add
	local.set	41
	local.get	28
	i64.const	-4
	i64.add 
	local.tee	28
	i64.const	0
	i64.ne  
	br_if   	0                               # 0: up to label9
# %bb.18:                               #   in Loop: Header=BB0_2 Depth=1
	end_loop
	local.get	30
	local.get	38
	i64.and 
	local.get	31
	i64.and 
	i64x2.splat
	local.set	44
	v128.const	2, 3
	local.set	41
	v128.const	0, 1
	local.set	42
	i64.const	64
	local.set	34
	i32.const	0
	local.set	23
.LBB0_19:                               #   Parent Loop BB0_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	loop    	                                # label10:
	local.get	14
	local.get	23
	i32.add 
	local.get	16
	local.get	15
	local.get	44
	i64x2.extract_lane	0
	local.tee	35
	local.get	42
	i64x2.extract_lane	0
	i64.shr_u
	i64x2.splat
	local.get	44
	i64x2.extract_lane	1
	local.tee	28
	local.get	42
	i64x2.extract_lane	1
	i64.shr_u
	i64x2.replace_lane	1
	local.get	69
	v128.and
	local.get	40
	i64x2.eq
	local.get	35
	local.get	41
	i64x2.extract_lane	0
	i64.shr_u
	i64x2.splat
	local.get	28
	local.get	41
	i64x2.extract_lane	1
	i64.shr_u
	i64x2.replace_lane	1
	local.get	69
	v128.and
	local.get	40
	i64x2.eq
	i8x16.shuffle	0, 1, 2, 3, 8, 9, 10, 11, 16, 17, 18, 19, 24, 25, 26, 27
	v128.bitselect
	local.tee	43
	i32x4.extract_lane	3
	local.get	23
	i32.add 
	i32.const	12
	i32.add 
	local.get	43
	i32x4.extract_lane	2
	local.get	23
	i32.add 
	i32.const	8
	i32.add 
	local.get	43
	i32x4.extract_lane	1
	local.get	23
	i32.add 
	i32.const	4
	i32.add 
	local.get	43
	i32x4.extract_lane	0
	local.get	23
	i32.add 
	v128.load32_splat	0
	v128.load32_lane	0, 1
	v128.load32_lane	0, 2
	v128.load32_lane	0, 3
	v128.store	0
	local.get	42
	local.get	39
	i64x2.add
	local.set	42
	local.get	23
	i32.const	16
	i32.add 
	local.set	23
	local.get	41
	local.get	39
	i64x2.add
	local.set	41
	local.get	34
	i64.const	-4
	i64.add 
	local.tee	34
	i64.const	0
	i64.ne  
	br_if   	0                               # 0: up to label10
# %bb.20:                               #   in Loop: Header=BB0_2 Depth=1
	end_loop
	local.get	12
	local.get	29
	i32.add 
	local.get	32
	local.get	30
	i64.and 
	local.get	31
	i64.and 
	i64.store	0
	local.get	13
	local.get	24
	i32.add 
	local.tee	23
	local.get	14
	v128.load	0
	v128.store	0:p2align=2
	local.get	23
	i32.const	16
	i32.add 
	local.get	14
	v128.load	16
	v128.store	0:p2align=2
	local.get	23
	i32.const	32
	i32.add 
	local.get	14
	v128.load	32
	v128.store	0:p2align=2
	local.get	23
	i32.const	48
	i32.add 
	local.get	14
	v128.load	48
	v128.store	0:p2align=2
	local.get	23
	i32.const	64
	i32.add 
	local.get	14
	v128.load	64
	v128.store	0:p2align=2
	local.get	23
	i32.const	80
	i32.add 
	local.get	14
	v128.load	80
	v128.store	0:p2align=2
	local.get	23
	i32.const	96
	i32.add 
	local.get	14
	v128.load	96
	v128.store	0:p2align=2
	local.get	23
	i32.const	112
	i32.add 
	local.get	14
	v128.load	112
	v128.store	0:p2align=2
	local.get	23
	i32.const	128
	i32.add 
	local.get	14
	v128.load	128
	v128.store	0:p2align=2
	local.get	23
	i32.const	144
	i32.add 
	local.get	14
	v128.load	144
	v128.store	0:p2align=2
	local.get	23
	i32.const	160
	i32.add 
	local.get	14
	v128.load	160
	v128.store	0:p2align=2
	local.get	23
	i32.const	176
	i32.add 
	local.get	14
	v128.load	176
	v128.store	0:p2align=2
	local.get	23
	i32.const	192
	i32.add 
	local.get	14
	v128.load	192
	v128.store	0:p2align=2
	local.get	23
	i32.const	208
	i32.add 
	local.get	14
	v128.load	208
	v128.store	0:p2align=2
	local.get	23
	i32.const	224
	i32.add 
	local.get	14
	v128.load	224
	v128.store	0:p2align=2
	local.get	23
	i32.const	240
	i32.add 
	local.get	14
	v128.load	240
	v128.store	0:p2align=2
	local.get	17
	i32.const	256
	i32.add 
	local.set	17
	local.get	18
	i32.const	256
	i32.add 
	local.set	18
	local.get	19
	i32.const	256
	i32.add 
	local.set	19
	local.get	20
	i32.const	256
	i32.add 
	local.set	20
	local.get	21
	i32.const	256
	i32.add 
	local.set	21
	local.get	22
	i64.const	1
	i64.add 
	local.tee	22
	i32.wrap_i64
	i32.const	6
	i32.shl 
	local.tee	23
	local.get	10
	i32.lt_s
	br_if   	0                               # 0: up to label1
.LBB0_21:
	end_loop
	end_block                               # label0:
	local.get	14
	i32.const	1792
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
