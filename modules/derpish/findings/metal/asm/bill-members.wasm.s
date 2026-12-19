	.text
	.file	"bill-members.c"
	.functype	derpish (i32, i32, i32, i32, i32, i32) -> ()
	.section	.text.derpish,"",@
	.hidden	derpish                         # -- Begin function derpish
	.globl	derpish
	.type	derpish,@function
derpish:                                # @derpish
	.functype	derpish (i32, i32, i32, i32, i32, i32) -> ()
	.local  	i64, i64, i64, i32, i32, i32, i64, i64, i32, i32
# %bb.0:
	block   	
	local.get	2
	i32.const	1
	i32.lt_s
	br_if   	0                               # 0: down to label0
# %bb.1:
	local.get	2
	i32.const	-1
	i32.add 
	i32.const	6
	i32.shr_u
	i32.const	1
	i32.add 
	i64.extend_i32_u
	local.set	6
	local.get	2
	i64.extend_i32_u
	local.set	7
	i64.const	0
	local.set	8
	local.get	5
	local.get	0
	i32.sub 
	i32.const	15
	i32.gt_u
	local.set	9
	local.get	5
	local.set	10
	local.get	0
	local.set	11
	i64.const	0
	local.set	12
.LBB0_2:                                # =>This Loop Header: Depth=1
                                        #     Child Loop BB0_4 Depth 2
	loop    	                                # label1:
	local.get	4
	local.get	8
	i32.wrap_i64
	i32.const	3
	i32.shl 
	local.tee	2
	i32.add 
	local.get	1
	local.get	2
	i32.add 
	i64.load	0
	i64.const	-1
	i64.const	-1
	local.get	7
	local.get	12
	i64.sub 
	local.tee	13
	i64.shl 
	i64.const	-1
	i64.xor 
	local.get	13
	i64.const	63
	i64.gt_s
	i64.select
	i64.and 
	i64.store	0
	block   	
	block   	
	local.get	9
	br_if   	0                               # 0: down to label3
# %bb.3:                                #   in Loop: Header=BB0_2 Depth=1
	i32.const	-256
	local.set	2
.LBB0_4:                                #   Parent Loop BB0_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	loop    	                                # label4:
	local.get	10
	local.get	2
	i32.add 
	local.tee	14
	i32.const	256
	i32.add 
	local.get	11
	local.get	2
	i32.add 
	local.tee	15
	i32.const	256
	i32.add 
	i32.load	0
	i32.store	0
	local.get	14
	i32.const	260
	i32.add 
	local.get	15
	i32.const	260
	i32.add 
	i32.load	0
	i32.store	0
	local.get	14
	i32.const	264
	i32.add 
	local.get	15
	i32.const	264
	i32.add 
	i32.load	0
	i32.store	0
	local.get	14
	i32.const	268
	i32.add 
	local.get	15
	i32.const	268
	i32.add 
	i32.load	0
	i32.store	0
	local.get	2
	i32.const	16
	i32.add 
	local.tee	2
	br_if   	0                               # 0: up to label4
	br      	2                               # 2: down to label2
.LBB0_5:                                #   in Loop: Header=BB0_2 Depth=1
	end_loop
	end_block                               # label3:
	local.get	5
	local.get	12
	i32.wrap_i64
	i32.const	2
	i32.shl 
	local.tee	14
	i32.add 
	local.tee	2
	local.get	0
	local.get	14
	i32.add 
	local.tee	14
	v128.load	0:p2align=2
	v128.store	0:p2align=2
	local.get	2
	i32.const	16
	i32.add 
	local.get	14
	v128.load	16:p2align=2
	v128.store	0:p2align=2
	local.get	2
	i32.const	32
	i32.add 
	local.get	14
	v128.load	32:p2align=2
	v128.store	0:p2align=2
	local.get	2
	i32.const	48
	i32.add 
	local.get	14
	v128.load	48:p2align=2
	v128.store	0:p2align=2
	local.get	2
	i32.const	64
	i32.add 
	local.get	14
	v128.load	64:p2align=2
	v128.store	0:p2align=2
	local.get	2
	i32.const	80
	i32.add 
	local.get	14
	v128.load	80:p2align=2
	v128.store	0:p2align=2
	local.get	2
	i32.const	96
	i32.add 
	local.get	14
	v128.load	96:p2align=2
	v128.store	0:p2align=2
	local.get	2
	i32.const	112
	i32.add 
	local.get	14
	v128.load	112:p2align=2
	v128.store	0:p2align=2
	local.get	2
	i32.const	128
	i32.add 
	local.get	14
	v128.load	128:p2align=2
	v128.store	0:p2align=2
	local.get	2
	i32.const	144
	i32.add 
	local.get	14
	v128.load	144:p2align=2
	v128.store	0:p2align=2
	local.get	2
	i32.const	160
	i32.add 
	local.get	14
	v128.load	160:p2align=2
	v128.store	0:p2align=2
	local.get	2
	i32.const	176
	i32.add 
	local.get	14
	v128.load	176:p2align=2
	v128.store	0:p2align=2
	local.get	2
	i32.const	192
	i32.add 
	local.get	14
	v128.load	192:p2align=2
	v128.store	0:p2align=2
	local.get	2
	i32.const	208
	i32.add 
	local.get	14
	v128.load	208:p2align=2
	v128.store	0:p2align=2
	local.get	2
	i32.const	224
	i32.add 
	local.get	14
	v128.load	224:p2align=2
	v128.store	0:p2align=2
	local.get	2
	i32.const	240
	i32.add 
	local.get	14
	v128.load	240:p2align=2
	v128.store	0:p2align=2
.LBB0_6:                                #   in Loop: Header=BB0_2 Depth=1
	end_block                               # label2:
	local.get	10
	i32.const	256
	i32.add 
	local.set	10
	local.get	11
	i32.const	256
	i32.add 
	local.set	11
	local.get	12
	i64.const	64
	i64.add 
	local.set	12
	local.get	8
	i64.const	1
	i64.add 
	local.tee	8
	local.get	6
	i64.ne  
	br_if   	0                               # 0: up to label1
.LBB0_7:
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
