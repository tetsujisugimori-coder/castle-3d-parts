"""One-time curation for historical model 172. The consumer only reads exact-ID values."""
import FreeCAD as A, json,sys
D=A.openDocument(sys.argv[1])
catalog={}
rules={
'foundation':('Pier_','W20FootStone','W20SillStone','W20Base_','W21Pad_','W23LowerStone'),
'floor_lower':('W23LowerFloor_','W23LowerJoist_','W23LowerGirder_'),
'floor_upper':('Joist_','Floor_','OpeningFloor_','Girder_C','OpeningTieS','SeatW','SeatE'),
'superstructure':('Post_','Beam_','UpperPost_','UpperBeam_','UpperGirder_','Sill'),
'roof':('Roof','RidgePost_','EaveSeat_','Rafter_','Deck_','CoverBoards_','Verge_','W21VergeLedger_'),
'wall':('Wall',),
'ladder':('Ladder','W20FootCradle','W21Keeper_','W21Pin_','W22Lock_','W23UpperSeat_')}
contacts=json.load(open(sys.argv[2]))['vertical_contacts_mm2']
for o in D.Objects:
 k=o.Name
 matches=[r for r,ps in rules.items() if k.startswith(ps)]
 assert len(matches)==1,(k,matches)
 role=matches[0]
 catalog[k]={'role':role,'use': {'foundation':'名目支持（礎石・受け・束の確定なし）','floor_lower':'下階歩行面／架構','floor_upper':'上階床・開口部架構','superstructure':'柱・梁・敷居等','roof':'屋根・小屋組','wall':'壁・開口・下地など','ladder':'梯子・受け・拘束部材'}[role],
 'material_candidate':'未確認' if role=='foundation' else '木質系の可能性・部位別確認未了',
 'support_ids':sorted(contacts.get(k,{})), 'connection_status':'名目鉛直接触のみ' if k in contacts else '未確認',
 'evidence':'城郭パーツ #104 / 仮設計。史資料による材・寸法の確定なし。'}
print(json.dumps(catalog,ensure_ascii=False,indent=2))
