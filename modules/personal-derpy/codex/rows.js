const pages=['Today','Team','Work','Journal','Studio','Start','Grow']
const seed={
 team:[['Hearth','Local · Village',18420,32000],['Codex','Cloud',9300,24000],['Gemini','Cloud',6800,24000],['Claude','Cloud',null,null]],
 work:[['Which date belongs on the report?',0,'Review','Orders.csv has both purchase and dispatch dates.','Use purchase date for demand. Keep dispatch for logistics.'],['Check duplicate orders',1,'Working'],['Draft a plain-language summary',2,'Queued'],['Read the field notes',0,'Done']],
 journal:[['Observed','Orders.csv · headers include purchase_date and dispatch_date.'],['Held','Check 2 · “date” has two meanings. No rows loaded.'],['Inferred','Purchase date may answer the demand question. Verify with the owner.']],
 pins:[],outbox:[],sound:false,paper:false
}
const stages=['Queued','Working','Review','Done']
const looks=[
 {inks:['#5ee1c1','#a59aff','#ffbf76','#93ccff'],speed:.095,alpha:.42},
 {inks:['#006656','#69459a','#ad400d','#215882'],speed:.064,alpha:.29}
]
