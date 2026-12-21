	.text
	.file	"share-per-member.c"
	.globaltype	__stack_pointer, i32
	.functype	derpish (i32, i32, i32, i32, i32, i32, i32, i32, i32, i32) -> ()
	.section	.text.derpish,"",@
	.hidden	derpish                         # -- Begin function derpish
	.globl	derpish
	.type	derpish,@function
derpish:                                # @derpish
	.functype	derpish (i32, i32, i32, i32, i32, i32, i32, i32, i32, i32) -> ()
	.local  	i32, i32, i64, i32, i32, i32, i32, i32, i32, i64, i32, i64, i64, i64, i32, i64, i64, i64, i64, v128, v128, v128, v128, v128, v128, v128, v128, v128
# %bb.0:
	global.get	__stack_pointer
	i32.const	512
	i32.sub 
	local.tee	10
	global.set	__stack_pointer
	block   	
	local.get	6
	i32.const	1
	i32.lt_s
	br_if   	0                               # 0: down to label0
# %bb.1:
	i32.const	0
	local.set	11
	i64.const	0
	local.set	12
	local.get	0
	local.set	13
	local.get	2
	local.set	14
.LBB0_2:                                # =>This Loop Header: Depth=1
                                        #     Child Loop BB0_3 Depth 2
                                        #     Child Loop BB0_5 Depth 2
                                        #     Child Loop BB0_11 Depth 2
	loop    	                                # label1:
	local.get	2
	local.get	11
	i32.const	2
	i32.shl 
	local.tee	15
	i32.add 
	local.set	16
	local.get	0
	local.get	15
	i32.add 
	local.set	17
	i64.const	-1
	local.get	6
	local.get	11
	i32.sub 
	local.tee	18
	i64.extend_i32_u
	i64.shl 
	i64.const	-1
	i64.xor 
	local.set	19
	local.get	5
	local.get	12
	i32.wrap_i64
	i32.const	3
	i32.shl 
	local.tee	20
	i32.add 
	i64.load	0
	local.set	21
	local.get	3
	local.get	20
	i32.add 
	i64.load	0
	local.set	22
	local.get	1
	local.get	20
	i32.add 
	i64.load	0
	local.set	23
	local.get	13
	local.set	11
	local.get	14
	local.set	24
	i64.const	0
	local.set	25
	i64.const	0
	local.set	26
.LBB0_3:                                #   Parent Loop BB0_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	loop    	                                # label2:
	local.get	11
	i64.load32_s	0
	local.get	24
	i64.load32_s	0
	i64.mul 
	local.tee	27
	i64.const	32
	i64.shr_u
	i32.wrap_i64
	local.get	27
	i32.wrap_i64
	i32.const	31
	i32.shr_s
	i32.eq  
	i64.extend_i32_u
	local.get	25
	i64.shl 
	local.get	26
	i64.or  
	local.set	26
	local.get	11
	i32.const	4
	i32.add 
	local.set	11
	local.get	24
	i32.const	4
	i32.add 
	local.set	24
	local.get	25
	i64.const	1
	i64.add 
	local.tee	25
	i64.const	64
	i64.ne  
	br_if   	0                               # 0: up to label2
# %bb.4:                                #   in Loop: Header=BB0_2 Depth=1
	end_loop
	local.get	10
	local.get	16
	v128.load	0:p2align=2
	local.get	17
	v128.load	0:p2align=2
	i32x4.mul
	v128.store	256
	local.get	10
	local.get	16
	v128.load	16:p2align=2
	local.get	17
	v128.load	16:p2align=2
	i32x4.mul
	v128.store	272
	local.get	10
	local.get	16
	v128.load	32:p2align=2
	local.get	17
	v128.load	32:p2align=2
	i32x4.mul
	v128.store	288
	local.get	10
	local.get	16
	v128.load	48:p2align=2
	local.get	17
	v128.load	48:p2align=2
	i32x4.mul
	v128.store	304
	local.get	10
	local.get	16
	v128.load	64:p2align=2
	local.get	17
	v128.load	64:p2align=2
	i32x4.mul
	v128.store	320
	local.get	10
	local.get	16
	v128.load	80:p2align=2
	local.get	17
	v128.load	80:p2align=2
	i32x4.mul
	v128.store	336
	local.get	10
	local.get	16
	v128.load	96:p2align=2
	local.get	17
	v128.load	96:p2align=2
	i32x4.mul
	v128.store	352
	local.get	10
	local.get	16
	v128.load	112:p2align=2
	local.get	17
	v128.load	112:p2align=2
	i32x4.mul
	v128.store	368
	local.get	10
	local.get	16
	v128.load	128:p2align=2
	local.get	17
	v128.load	128:p2align=2
	i32x4.mul
	v128.store	384
	local.get	10
	local.get	16
	v128.load	144:p2align=2
	local.get	17
	v128.load	144:p2align=2
	i32x4.mul
	v128.store	400
	local.get	10
	local.get	16
	v128.load	160:p2align=2
	local.get	17
	v128.load	160:p2align=2
	i32x4.mul
	v128.store	416
	local.get	10
	local.get	16
	v128.load	176:p2align=2
	local.get	17
	v128.load	176:p2align=2
	i32x4.mul
	v128.store	432
	local.get	10
	local.get	16
	v128.load	192:p2align=2
	local.get	17
	v128.load	192:p2align=2
	i32x4.mul
	v128.store	448
	local.get	10
	local.get	16
	v128.load	208:p2align=2
	local.get	17
	v128.load	208:p2align=2
	i32x4.mul
	v128.store	464
	local.get	10
	local.get	16
	v128.load	224:p2align=2
	local.get	17
	v128.load	224:p2align=2
	i32x4.mul
	v128.store	480
	local.get	10
	local.get	16
	v128.load	240:p2align=2
	local.get	17
	v128.load	240:p2align=2
	i32x4.mul
	v128.store	496
	i64.const	-1
	local.get	19
	local.get	18
	i32.const	63
	i32.gt_s
	i64.select
	local.set	28
	i64.const	0
	local.set	25
	i32.const	0
	local.set	11
	i64.const	0
	local.set	19
.LBB0_5:                                #   Parent Loop BB0_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	loop    	                                # label3:
	i64.const	0
	local.set	27
	block   	
	local.get	4
	local.get	11
	i32.add 
	i32.load	0
	local.tee	24
	i32.eqz
	br_if   	0                               # 0: down to label4
# %bb.6:                                #   in Loop: Header=BB0_5 Depth=2
	block   	
	local.get	10
	i32.const	256
	i32.add 
	local.get	11
	i32.add 
	i32.load	0
	local.tee	16
	i32.const	-2147483648
	i32.ne  
	br_if   	0                               # 0: down to label5
# %bb.7:                                #   in Loop: Header=BB0_5 Depth=2
	i64.const	0
	local.set	27
	local.get	24
	i32.const	-1
	i32.eq  
	br_if   	1                               # 1: down to label4
.LBB0_8:                                #   in Loop: Header=BB0_5 Depth=2
	end_block                               # label5:
	local.get	16
	local.get	24
	i32.rem_s
	i32.eqz
	i64.extend_i32_u
	local.set	27
.LBB0_9:                                #   in Loop: Header=BB0_5 Depth=2
	end_block                               # label4:
	local.get	11
	i32.const	4
	i32.add 
	local.set	11
	local.get	27
	local.get	25
	i64.shl 
	local.get	19
	i64.or  
	local.set	19
	local.get	25
	i64.const	1
	i64.add 
	local.tee	25
	i64.const	64
	i64.ne  
	br_if   	0                               # 0: up to label3
# %bb.10:                               #   in Loop: Header=BB0_2 Depth=1
	end_loop
	local.get	23
	local.get	28
	i64.and 
	local.get	22
	i64.and 
	local.get	21
	i64.and 
	local.get	26
	i64.and 
	local.set	25
	i32.const	0
	local.set	11
.LBB0_11:                               #   Parent Loop BB0_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	loop    	                                # label6:
	block   	
	local.get	4
	local.get	11
	i32.add 
	v128.load	0:p2align=2
	local.tee	29
	v128.const	0, 0, 0, 0
	local.tee	30
	i32x4.ne
	local.tee	31
	local.get	10
	i32.const	256
	i32.add 
	local.get	11
	i32.add 
	v128.load	0
	local.tee	32
	v128.const	-2147483648, -2147483648, -2147483648, -2147483648
	i32x4.eq
	local.get	29
	v128.const	-1, -1, -1, -1
	i32x4.eq
	v128.and
	local.tee	33
	v128.andnot
	local.tee	34
	i32x4.extract_lane	0
	i32.const	1
	i32.and 
	i32.eqz
	br_if   	0                               # 0: down to label7
# %bb.12:                               #   in Loop: Header=BB0_11 Depth=2
	local.get	32
	i32x4.extract_lane	0
	local.get	29
	i32x4.extract_lane	0
	i32.rem_s
	i32x4.splat
	local.set	35
.LBB0_13:                               #   in Loop: Header=BB0_11 Depth=2
	end_block                               # label7:
	block   	
	local.get	34
	i32x4.extract_lane	1
	i32.const	1
	i32.and 
	i32.eqz
	br_if   	0                               # 0: down to label8
# %bb.14:                               #   in Loop: Header=BB0_11 Depth=2
	local.get	35
	local.get	32
	i32x4.extract_lane	1
	local.get	29
	i32x4.extract_lane	1
	i32.rem_s
	i32x4.replace_lane	1
	local.set	35
.LBB0_15:                               #   in Loop: Header=BB0_11 Depth=2
	end_block                               # label8:
	block   	
	local.get	34
	i32x4.extract_lane	2
	i32.const	1
	i32.and 
	i32.eqz
	br_if   	0                               # 0: down to label9
# %bb.16:                               #   in Loop: Header=BB0_11 Depth=2
	local.get	35
	local.get	32
	i32x4.extract_lane	2
	local.get	29
	i32x4.extract_lane	2
	i32.rem_s
	i32x4.replace_lane	2
	local.set	35
.LBB0_17:                               #   in Loop: Header=BB0_11 Depth=2
	end_block                               # label9:
	block   	
	local.get	34
	i32x4.extract_lane	3
	i32.const	1
	i32.and 
	i32.eqz
	br_if   	0                               # 0: down to label10
# %bb.18:                               #   in Loop: Header=BB0_11 Depth=2
	local.get	35
	local.get	32
	i32x4.extract_lane	3
	local.get	29
	i32x4.extract_lane	3
	i32.rem_s
	i32x4.replace_lane	3
	local.set	35
.LBB0_19:                               #   in Loop: Header=BB0_11 Depth=2
	end_block                               # label10:
	block   	
	local.get	34
	local.get	35
	local.get	30
	i32x4.eq
	v128.and
	local.tee	36
	i32x4.extract_lane	0
	i32.const	1
	i32.and 
	i32.eqz
	br_if   	0                               # 0: down to label11
# %bb.20:                               #   in Loop: Header=BB0_11 Depth=2
	local.get	32
	i32x4.extract_lane	0
	local.get	29
	i32x4.extract_lane	0
	i32.div_s
	i32x4.splat
	local.set	37
.LBB0_21:                               #   in Loop: Header=BB0_11 Depth=2
	end_block                               # label11:
	block   	
	local.get	36
	i32x4.extract_lane	1
	i32.const	1
	i32.and 
	i32.eqz
	br_if   	0                               # 0: down to label12
# %bb.22:                               #   in Loop: Header=BB0_11 Depth=2
	local.get	37
	local.get	32
	i32x4.extract_lane	1
	local.get	29
	i32x4.extract_lane	1
	i32.div_s
	i32x4.replace_lane	1
	local.set	37
.LBB0_23:                               #   in Loop: Header=BB0_11 Depth=2
	end_block                               # label12:
	block   	
	local.get	36
	i32x4.extract_lane	2
	i32.const	1
	i32.and 
	i32.eqz
	br_if   	0                               # 0: down to label13
# %bb.24:                               #   in Loop: Header=BB0_11 Depth=2
	local.get	37
	local.get	32
	i32x4.extract_lane	2
	local.get	29
	i32x4.extract_lane	2
	i32.div_s
	i32x4.replace_lane	2
	local.set	37
.LBB0_25:                               #   in Loop: Header=BB0_11 Depth=2
	end_block                               # label13:
	block   	
	local.get	36
	i32x4.extract_lane	3
	i32.const	1
	i32.and 
	i32.eqz
	br_if   	0                               # 0: down to label14
# %bb.26:                               #   in Loop: Header=BB0_11 Depth=2
	local.get	37
	local.get	32
	i32x4.extract_lane	3
	local.get	29
	i32x4.extract_lane	3
	i32.div_s
	i32x4.replace_lane	3
	local.set	37
.LBB0_27:                               #   in Loop: Header=BB0_11 Depth=2
	end_block                               # label14:
	local.get	10
	local.get	11
	i32.add 
	local.get	30
	local.get	37
	local.get	33
	local.get	34
	local.get	35
	local.get	30
	i32x4.ne
	v128.and
	v128.or
	v128.bitselect
	local.get	30
	local.get	31
	v128.bitselect
	v128.store	0
	local.get	11
	i32.const	16
	i32.add 
	local.tee	11
	i32.const	256
	i32.ne  
	br_if   	0                               # 0: up to label6
# %bb.28:                               #   in Loop: Header=BB0_2 Depth=1
	end_loop
	local.get	8
	local.get	20
	i32.add 
	local.get	25
	local.get	19
	i64.and 
	i64.store	0
	local.get	9
	local.get	15
	i32.add 
	local.tee	11
	local.get	10
	v128.load	0
	v128.store	0:p2align=2
	local.get	11
	i32.const	16
	i32.add 
	local.get	10
	v128.load	16
	v128.store	0:p2align=2
	local.get	11
	i32.const	32
	i32.add 
	local.get	10
	v128.load	32
	v128.store	0:p2align=2
	local.get	11
	i32.const	48
	i32.add 
	local.get	10
	v128.load	48
	v128.store	0:p2align=2
	local.get	11
	i32.const	64
	i32.add 
	local.get	10
	v128.load	64
	v128.store	0:p2align=2
	local.get	11
	i32.const	80
	i32.add 
	local.get	10
	v128.load	80
	v128.store	0:p2align=2
	local.get	11
	i32.const	96
	i32.add 
	local.get	10
	v128.load	96
	v128.store	0:p2align=2
	local.get	11
	i32.const	112
	i32.add 
	local.get	10
	v128.load	112
	v128.store	0:p2align=2
	local.get	11
	i32.const	128
	i32.add 
	local.get	10
	v128.load	128
	v128.store	0:p2align=2
	local.get	11
	i32.const	144
	i32.add 
	local.get	10
	v128.load	144
	v128.store	0:p2align=2
	local.get	11
	i32.const	160
	i32.add 
	local.get	10
	v128.load	160
	v128.store	0:p2align=2
	local.get	11
	i32.const	176
	i32.add 
	local.get	10
	v128.load	176
	v128.store	0:p2align=2
	local.get	11
	i32.const	192
	i32.add 
	local.get	10
	v128.load	192
	v128.store	0:p2align=2
	local.get	11
	i32.const	208
	i32.add 
	local.get	10
	v128.load	208
	v128.store	0:p2align=2
	local.get	11
	i32.const	224
	i32.add 
	local.get	10
	v128.load	224
	v128.store	0:p2align=2
	local.get	11
	i32.const	240
	i32.add 
	local.get	10
	v128.load	240
	v128.store	0:p2align=2
	local.get	4
	i32.const	256
	i32.add 
	local.set	4
	local.get	13
	i32.const	256
	i32.add 
	local.set	13
	local.get	14
	i32.const	256
	i32.add 
	local.set	14
	local.get	12
	i64.const	1
	i64.add 
	local.tee	12
	i32.wrap_i64
	i32.const	6
	i32.shl 
	local.tee	11
	local.get	6
	i32.lt_s
	br_if   	0                               # 0: up to label1
.LBB0_29:
	end_loop
	end_block                               # label0:
	local.get	10
	i32.const	512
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
