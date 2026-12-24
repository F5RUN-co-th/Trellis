"""Card AD-4 — fine-cadence quarterly refit · design v5 + Alt-G/Alt-2 (card §0 NORMATIVE N1-N13 · SPEC_SHA ท้ายไฟล์)
Spec: Plan/TRELLIS-010_card_AD4_fine_cadence.md (commit spec = freeze N11) · claim ยังไม่จอง
null (§0 N1) = C1-full circular shift s ∈ {0..m−1} ของ payoff-tuple (rl,rs,pL,pS) บน prefix rows · global ทุก fold พร้อมกัน (Alt-G)
  · annual arm refit ทุก fold ต่อ draw (Alt-2 · ไม่มี dispatch cache/refit) · statistic S1_rot operative + S1_evalorig descriptive (§0 N8)
eligibility (§0 N2) = KS⁺ integer-lattice: ineligible ⟺ ks_units > KS_T_UNITS·100 · α*_dec (§0 N3) = min(q05 pooled N=400 ของ null ของ main, .05)
contingency (§0 N5) mechanical · rule R6 (§0 N4 verbatim ของวิน) · gates RG1-RG15 (§4-v4 = SSOT) · worlds/N (§0 N6 ห้ามลด)
⛔ certify v1 (ad4_cert_out/ · f99031e) = KNOWN-DEFECT (card §6.1 · F1 null-retention 27.8% · F2 calib-world ≠ H0 · F4 FAIL-loud ไม่ implement)
  · code ของ v1 = checkout f99031e (card §7.1 :148) · oracle CSV = read-only เสมอ (RG7) · ไฟล์นี้หลัง commit spec 8271163 = ขั้น 2 implement (วินอนุมัติ 2026-09-09)
ขั้น 2 implement (§7 scope (1)-(16)): s1_quart(w, perms, segs, rotate_payoff, annual_fn=refit_annual) · refit_annual · label_perms 3 variant + legacy oracle
  · p_one schema 41/42/44 · synth_h0_world / synth_h0_stress_world · cert_chunk v2 (newline="\\n" · os.replace · header identity) · cert_report_v2 (OPERATIVE block + NON-OP)
  · mode_regress RG1-RG15 · governance: SEARCH 2012-2020 · lockbox/guard ไม่แตะ · quarterly บน real payoff = main เท่านั้น (mode_main · E-12 · ปฏิเสธรันจนกว่า FROZEN_CERT ถูก pin)
modes: regress [--skip-rg14] · rg14 · cert_v2 <variant> <world> [cell] k0 k1 · pilot k0 k1 · cert_report_v2 · cert_report (v1 คู่เทียบ) · main
runner: cert_v2/pilot บังคับ OPENBLAS/OMP/MKL_NUM_THREADS=1 (ตั้งก่อน import numpy)
"""
import sys, time, os, io, ast as _ast, zlib, hashlib, json, subprocess
if len(sys.argv) > 1 and sys.argv[1] in ("cert_v2", "pilot", "rg14", "regress", "main"):
    for _k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[_k] = "1"
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ad1_card import AD1, synth_stable_world
from ad2_card import AD2
from tp1_card import fit_predict
from direction_at_real_exit import _rng

PERM_ROOT = 20260723         # seed root (ประกาศ · v1 เดิม · RG7 oracle ผูก)
ALPHA_NOM = 0.05
B_LABEL = 40                 # legacy block-size (v1 · RG7 oracle เท่านั้น · ไม่ใช่ production)
B_PERM = 1000                # main · บรรทัดละค่า: supervisor อ่านด้วย AST (host19_state.main_deadline)
B_ESC = 5000                 # escalation เมื่อ p ∈ [α/2, 2α] (ad2_card.py:131-136)
CERT_N = 200
CERT_N_POWER = 50            # [R3 ≥50]
B0_CAL = 99
POWER_CELLS = ((1, 0.10), (2, 0.10), (3, 0.10), (1, 0.15), (2, 0.15), (3, 0.15), (1, 0.20))
CERT_DIR = os.path.join(HERE, "ad4_cert_out")            # v1 oracle · READ-ONLY (RG7 guard)
CERT_DIR_V2 = os.path.join(HERE, "ad4_cert_out_v2")      # v2 chunks
CARD_PATH = os.path.join(os.path.dirname(HERE), "Plan", "TRELLIS-010_card_AD4_fine_cadence.md")
FROZEN_CERT = {'null_of_main': 'c1full',
 'eligible': True,
 'ks_units': 400,
 'collapse_rows': 0,
 'q05': 0.05,
 'alpha_dec': 0.05,
 'thr_rank': 5,
 'max_det_rank': 7,
 'branch': 'ESTIMATION',
 'charge': '17/40',
 'closure_sha_cert': '9ed0224ca89c7d90058532f60383629b6db88e171d3d70140361fa1e384f1ace',
 'chunks_operative': [('flip_c0_0_1.csv', 'c0cf0a17aaad120a6bda85e5dea0fefae56dc6cd3a5b012b1eb95bdef0f44af0'),
                      ('flip_c0_1_26.csv', 'e4fd447170144cb61dd4eae54ca2baa9b34093c96985db588085ac6574ccd983'),
                      ('flip_c0_26_50.csv', '481423422a5b2e59df503f85aa3fe0cf2738f7a649231dbdcd2c9802ea5a3702'),
                      ('flip_c1_0_1.csv', 'ddb8cb82abc44b8aaf6eb72492ef2c4cd205ef1f638879b89ea6a40386cff42f'),
                      ('flip_c1_1_26.csv', 'b48b1cfc7fcb22c7b3f395f96135cc1608b2c4b633cb9e26186732640b9368b2'),
                      ('flip_c1_26_50.csv', '2e4f0abc9d5c3724d21f3a352afce7a48bbb62ad57fbc92473691b8e52f98bb1'),
                      ('flip_c2_0_1.csv', '83a03aab04fe8c78a0eb2028d97e0a7509c43b7657b5e24ba8c64b2d4eb8c739'),
                      ('flip_c2_1_26.csv', '663112c2238e4383b3ed8bf10bfe849bf1d98c482b7025adfda1c5d762c80f89'),
                      ('flip_c2_26_50.csv', 'e5e737711d94163a6a28039f22143b6935c62ed3a28de09eb86be7356fc38f37'),
                      ('flip_c3_0_1.csv', 'd71b581b6210f8cb271a6371062c84a7c826b1349d71d6905d75fe31493eed30'),
                      ('flip_c3_1_26.csv', 'f4e3ad879807e568a6647af5a7743c3dfea85ccc7232b2dfe2febcad5cffaf3f'),
                      ('flip_c3_26_50.csv', 'ec20a01b406b1311002f9f9df49ff3e1712a60eb13644bb29e64de0f897e3023'),
                      ('flip_c4_0_1.csv', 'bb473b9e55c77bca53a39862609f235e6ffc157f1e28c971d23d89d78826a869'),
                      ('flip_c4_1_26.csv', '6d2d3e755b259a94be345a090ada9a5ce086300b7f75c0bf2fe9518c092ef56d'),
                      ('flip_c4_26_50.csv', '540cf0f8c0129983749a8554fc4750ae25e0f46caeefda6d500fdd5bd0053db2'),
                      ('flip_c5_0_1.csv', '5514a155855561888f2115a877dfbcf86d420bba2332c48061c245ad8bf68143'),
                      ('flip_c5_1_26.csv', '1fc43884035318c080cfecc115ed72790c959d4b27e41c94f3125672493b0517'),
                      ('flip_c5_26_50.csv', 'a82034aeddedb7456b8a127d587da3fe9a4b0679f65977ccc00824b02074c2c7'),
                      ('flip_c6_0_1.csv', 'e3ecdb7416ae3d65654651bd00e362caeb7dc758aaf92a9144238e206f2874fa'),
                      ('flip_c6_1_26.csv', 'a91e1aaf0fee43e74cd96dc0b3642f6a76a808a7c8e8f083a4771b09324362db'),
                      ('flip_c6_26_50.csv', '2544e09c6103b4dc1222da6691bdc57f85c39d605340ad7faa1367bc1017cc1d'),
                      ('h0cal_0_1.csv', 'a38b1f36a9de3f93c022d695eb7236a69813540daf39c4ecc73b015d33e4b9db'),
                      ('h0cal_101_126.csv', '96f3866ec659ac72fd2a835d24fb26669a00f2cd420487fd1f607cbd689433db'),
                      ('h0cal_126_151.csv', '63df9d779585482b0953e6c27fdfd4d90208bd79a4c9fe67af0d32e06423145e'),
                      ('h0cal_151_176.csv', 'b95cc7d39481ac48be453d144457a1050c9fee05e049aac61abcb3fb19498662'),
                      ('h0cal_176_200.csv', '80b7dccc6154ccb86f32d7e044c263e1324e138e187114636937654afad9f6f5'),
                      ('h0cal_1_26.csv', '035368db536c62045fde0438d1d919c3aef9c5343636e3306fd6ce2c123e6216'),
                      ('h0cal_26_51.csv', '89a046c7ecdaf89801d108b14db379994f0632c2f127d839aa113833eca80bf1'),
                      ('h0cal_51_76.csv', 'd67e4944d9e8b51741d0f6a4970008e7ccf67c21469191cdd482cd1caa7a6044'),
                      ('h0cal_76_101.csv', '802beae203d26ea07c66ddb03cd04d1bcffb04658b683a72db757f951facaea7'),
                      ('h0val_0_1.csv', '70b3681a86a27926b787410d8699c533f3d7a52871f332038b912ea06d1deeee'),
                      ('h0val_101_126.csv', '9a4dd0d846adc8801224a6a22048117584e4f82cd4f0e538db9779ccc5292fb2'),
                      ('h0val_126_151.csv', '825fa570d9e2ed2b054366a8e39ecd334f4c25ed068696d80c881e1eb8a3d5e7'),
                      ('h0val_151_176.csv', '97f43bf25a2cab6565ba8eaddd57ef748aed5e674e4ce363218c30049c21a22a'),
                      ('h0val_176_200.csv', 'a1ea48b21a9c35035d4647908339b9f07170c464f29be9500fb327102cf8fb61'),
                      ('h0val_1_26.csv', '9a7ce0c4f745a5477325b9343e9fca2d7b787e89a3e73fbd0156886386aa8b91'),
                      ('h0val_26_51.csv', '8e06beb0b3ceaf7ea0d7ceb9be81d4ff8cd8357e1b572ce43eff40084136dbb6'),
                      ('h0val_51_76.csv', 'bf78970a7ac49d4f2206dd0a8a2db2f7cc4ab65f6e8918967cf41bb8cf886481'),
                      ('h0val_76_101.csv', '6be352d9cbc58b23ed9747778c89682c20bfb665507c148a7814b462743c63e3')],
 'chunks_all': [('c1full/flip_c0_0_1.csv', 'c0cf0a17aaad120a6bda85e5dea0fefae56dc6cd3a5b012b1eb95bdef0f44af0'),
                ('c1full/flip_c0_1_26.csv', 'e4fd447170144cb61dd4eae54ca2baa9b34093c96985db588085ac6574ccd983'),
                ('c1full/flip_c0_26_50.csv', '481423422a5b2e59df503f85aa3fe0cf2738f7a649231dbdcd2c9802ea5a3702'),
                ('c1full/flip_c1_0_1.csv', 'ddb8cb82abc44b8aaf6eb72492ef2c4cd205ef1f638879b89ea6a40386cff42f'),
                ('c1full/flip_c1_1_26.csv', 'b48b1cfc7fcb22c7b3f395f96135cc1608b2c4b633cb9e26186732640b9368b2'),
                ('c1full/flip_c1_26_50.csv', '2e4f0abc9d5c3724d21f3a352afce7a48bbb62ad57fbc92473691b8e52f98bb1'),
                ('c1full/flip_c2_0_1.csv', '83a03aab04fe8c78a0eb2028d97e0a7509c43b7657b5e24ba8c64b2d4eb8c739'),
                ('c1full/flip_c2_1_26.csv', '663112c2238e4383b3ed8bf10bfe849bf1d98c482b7025adfda1c5d762c80f89'),
                ('c1full/flip_c2_26_50.csv', 'e5e737711d94163a6a28039f22143b6935c62ed3a28de09eb86be7356fc38f37'),
                ('c1full/flip_c3_0_1.csv', 'd71b581b6210f8cb271a6371062c84a7c826b1349d71d6905d75fe31493eed30'),
                ('c1full/flip_c3_1_26.csv', 'f4e3ad879807e568a6647af5a7743c3dfea85ccc7232b2dfe2febcad5cffaf3f'),
                ('c1full/flip_c3_26_50.csv', 'ec20a01b406b1311002f9f9df49ff3e1712a60eb13644bb29e64de0f897e3023'),
                ('c1full/flip_c4_0_1.csv', 'bb473b9e55c77bca53a39862609f235e6ffc157f1e28c971d23d89d78826a869'),
                ('c1full/flip_c4_1_26.csv', '6d2d3e755b259a94be345a090ada9a5ce086300b7f75c0bf2fe9518c092ef56d'),
                ('c1full/flip_c4_26_50.csv', '540cf0f8c0129983749a8554fc4750ae25e0f46caeefda6d500fdd5bd0053db2'),
                ('c1full/flip_c5_0_1.csv', '5514a155855561888f2115a877dfbcf86d420bba2332c48061c245ad8bf68143'),
                ('c1full/flip_c5_1_26.csv', '1fc43884035318c080cfecc115ed72790c959d4b27e41c94f3125672493b0517'),
                ('c1full/flip_c5_26_50.csv', 'a82034aeddedb7456b8a127d587da3fe9a4b0679f65977ccc00824b02074c2c7'),
                ('c1full/flip_c6_0_1.csv', 'e3ecdb7416ae3d65654651bd00e362caeb7dc758aaf92a9144238e206f2874fa'),
                ('c1full/flip_c6_1_26.csv', 'a91e1aaf0fee43e74cd96dc0b3642f6a76a808a7c8e8f083a4771b09324362db'),
                ('c1full/flip_c6_26_50.csv', '2544e09c6103b4dc1222da6691bdc57f85c39d605340ad7faa1367bc1017cc1d'),
                ('c1full/h0cal_0_1.csv', 'a38b1f36a9de3f93c022d695eb7236a69813540daf39c4ecc73b015d33e4b9db'),
                ('c1full/h0cal_101_126.csv', '96f3866ec659ac72fd2a835d24fb26669a00f2cd420487fd1f607cbd689433db'),
                ('c1full/h0cal_126_151.csv', '63df9d779585482b0953e6c27fdfd4d90208bd79a4c9fe67af0d32e06423145e'),
                ('c1full/h0cal_151_176.csv', 'b95cc7d39481ac48be453d144457a1050c9fee05e049aac61abcb3fb19498662'),
                ('c1full/h0cal_176_200.csv', '80b7dccc6154ccb86f32d7e044c263e1324e138e187114636937654afad9f6f5'),
                ('c1full/h0cal_1_26.csv', '035368db536c62045fde0438d1d919c3aef9c5343636e3306fd6ce2c123e6216'),
                ('c1full/h0cal_26_51.csv', '89a046c7ecdaf89801d108b14db379994f0632c2f127d839aa113833eca80bf1'),
                ('c1full/h0cal_51_76.csv', 'd67e4944d9e8b51741d0f6a4970008e7ccf67c21469191cdd482cd1caa7a6044'),
                ('c1full/h0cal_76_101.csv', '802beae203d26ea07c66ddb03cd04d1bcffb04658b683a72db757f951facaea7'),
                ('c1full/h0pilot_0_30.csv', '223355d950e1c195abe824ada516033b639bbc7f46542b2ee7753e400a704e1e'),
                ('c1full/h0stress_0_1.csv', '2b895087a953abaea896be3eeeb2ba841f4e5d4b04debe62f51571b79e6a20c2'),
                ('c1full/h0stress_101_126.csv', '7134c25145b2710fbeb7edc33a65444246ad0191ecc159bc73d27be9e6d5e74f'),
                ('c1full/h0stress_126_151.csv', 'ef41d9f95c44b9bd773255103dd787b0ac2664fd29598e2184f8a229597c6eba'),
                ('c1full/h0stress_151_176.csv', '39e914de9cc1d46e29a59955faef0823dbe0bd64a6f30aec4424cbfd55136e49'),
                ('c1full/h0stress_176_200.csv', 'cdfffd9fa644ee74459417e4724d0c0569d1f0c539f253f02b438a830ce6dd8e'),
                ('c1full/h0stress_1_26.csv', 'fac7332b2f842bbcd9cec3d824174371b17ce1ca870e645583e56c160280bcf1'),
                ('c1full/h0stress_26_51.csv', 'a015b320928ec7af2cb06e5f579d6927644ef104b1f335fd5e18b94301bd0ea4'),
                ('c1full/h0stress_51_76.csv', '6a48ba6c0f036503290f46265a4211ba8b3e64b2caec1ee6a99bdee4c421b25f'),
                ('c1full/h0stress_76_101.csv', 'b3e6092e599c14fee4c05e49174605dfb23d09b74097af5258d361a4e849bec4'),
                ('c1full/h0val_0_1.csv', '70b3681a86a27926b787410d8699c533f3d7a52871f332038b912ea06d1deeee'),
                ('c1full/h0val_101_126.csv', '9a4dd0d846adc8801224a6a22048117584e4f82cd4f0e538db9779ccc5292fb2'),
                ('c1full/h0val_126_151.csv', '825fa570d9e2ed2b054366a8e39ecd334f4c25ed068696d80c881e1eb8a3d5e7'),
                ('c1full/h0val_151_176.csv', '97f43bf25a2cab6565ba8eaddd57ef748aed5e674e4ce363218c30049c21a22a'),
                ('c1full/h0val_176_200.csv', 'a1ea48b21a9c35035d4647908339b9f07170c464f29be9500fb327102cf8fb61'),
                ('c1full/h0val_1_26.csv', '9a7ce0c4f745a5477325b9343e9fca2d7b787e89a3e73fbd0156886386aa8b91'),
                ('c1full/h0val_26_51.csv', '8e06beb0b3ceaf7ea0d7ceb9be81d4ff8cd8357e1b572ce43eff40084136dbb6'),
                ('c1full/h0val_51_76.csv', 'bf78970a7ac49d4f2206dd0a8a2db2f7cc4ab65f6e8918967cf41bb8cf886481'),
                ('c1full/h0val_76_101.csv', '6be352d9cbc58b23ed9747778c89682c20bfb665507c148a7814b462743c63e3'),
                ('c1full/stable_0_1.csv', '2d41faeeb9b696797a02fbda77585c77a854143280630d525c6efa29900db413'),
                ('c1full/stable_101_126.csv', 'b5a7e3a888652dff2273b64a0614553a74e04d7dddbc7150d75d64ca55eb308d'),
                ('c1full/stable_126_151.csv', '506cbacbde05f3856f2815e5b3a27bd69d85520ca7576818f490b11094351b93'),
                ('c1full/stable_151_176.csv', '9dbb3bfaeeba6ee9ea33a41b96e5b23bb8565975b836b647dd446c92af4ec488'),
                ('c1full/stable_176_200.csv', '135c084aba40cd52cec20aaa2730a4135bb7e381c2590a07be5f40c8d0c91884'),
                ('c1full/stable_1_26.csv', '394816e43c58d124d52ff9b3edfe78d0de8d3761cf3fb20ab4e01773a6106fef'),
                ('c1full/stable_26_51.csv', '35f745e6d3915b367f76ca208370b464a755ba728d8dbf9b70626bf8b4eb6eed'),
                ('c1full/stable_51_76.csv', '27499e04093bdaedd62317921536429e002cb464462da47d9055c702b6f19dca'),
                ('c1full/stable_76_101.csv', 'b8c5324317f42c34164c94873c69b48f79c850ae7142160a8022508a845cb8ca'),
                ('c1restr/flip_c0_0_1.csv', '6427f2709e8022abf281b00c494c4564271cf3b697e373a1d26c89bcb968eeb8'),
                ('c1restr/flip_c0_11_16.csv', '99a4cff5aa25b3d6cb11344e1282d6f2e39ee600f62c8b64499969a217bff319'),
                ('c1restr/flip_c0_16_21.csv', 'd9d342ff063f873ba6ddf8d11a52a5daef90c68cc7fe41f53f6b689d548b7c46'),
                ('c1restr/flip_c0_1_6.csv', '78fb958274125f30261926298d7136e51335190cfde2959fb6081b2ad281bf95'),
                ('c1restr/flip_c0_21_26.csv', 'f9f6eb6cc96f94bf1a04df9861ad23e14a05ee15cfded276ac33f2c802f1714d'),
                ('c1restr/flip_c0_26_31.csv', '9ce7b0b4b1f83e085c29a8db7158f72bc1b140249031fe8747d3fa74e6590d3c'),
                ('c1restr/flip_c0_31_36.csv', '42113797ead92be88264902c97622e2f5f9a7aaec372bc2118579640da21751e'),
                ('c1restr/flip_c0_36_41.csv', 'e5a9407b3b2f12cbd82aa5460988754227f511ca3b5bb5d67bcb88d00f6c33bc'),
                ('c1restr/flip_c0_41_46.csv', '2a49eb99fdc3c3274841c6b55ab45904fb8f6a3893db857c52fa31b747bdaba6'),
                ('c1restr/flip_c0_46_50.csv', '172bc6c8f869b72fee9889f10dae40410c0183a2ce63bb25ad7b0ee61cfac7ea'),
                ('c1restr/flip_c0_6_11.csv', '52054ebe89f0dac2d0fb5cea69ed271947dfd18c73c70e0eed28f4e0d45be070'),
                ('c1restr/flip_c1_0_1.csv', 'cb88c4edc63433ca77521482f6db61ba3a9669e628106be98efd3654ab51f3aa'),
                ('c1restr/flip_c1_11_16.csv', 'd7bfdd20534c5de3925546d94b3856e57178cc8a428e6dfb5f54f977d5af0f67'),
                ('c1restr/flip_c1_16_21.csv', 'c4a9992911ebc904511123fc02a2c424d7d678438174b9efc39dc45fc83d50a4'),
                ('c1restr/flip_c1_1_6.csv', '58ec36ddf570aab1ef248d83df7b4e410157f3c2aa4a6267b03d58f176f7c246'),
                ('c1restr/flip_c1_21_26.csv', '7a06363999f10f76224d91061b12d60dca15133f40fe01a717193533398a2a00'),
                ('c1restr/flip_c1_26_31.csv', 'bdc9f3241692486a652d8eab441306a7dd7d3f1e4a6a859759a54af089a6c354'),
                ('c1restr/flip_c1_31_36.csv', '689a1b4bff2e544d2ff5e5707069af11c8eb66b0834a276213e0f76b2275c9b4'),
                ('c1restr/flip_c1_36_41.csv', '3f8facdf94f86de5e0090456c2f1d0fb5d61efc86083359129f801df4b16dae0'),
                ('c1restr/flip_c1_41_46.csv', '177587cbd378e966881987e27f7b2bcba5b87c3fb17d7524c0cbf8d83eb71fd1'),
                ('c1restr/flip_c1_46_50.csv', '9785930ecaa9f9c2b5193fda737e08f66507cb6425c4753aa54feca26109af09'),
                ('c1restr/flip_c1_6_11.csv', 'ee66b80673065d39b4374b2e01ce6c61b3b759dadd7a8108e3b46c90e773b9e7'),
                ('c1restr/flip_c2_0_1.csv', 'd67f3c239ab1216b027da140008dc05a7256974bf7b1b91acc1c80d971eb222e'),
                ('c1restr/flip_c2_11_16.csv', 'd944694469cdf608034f6c334ce7e4ae0da9f6db0e7f890252d4af0efec1e255'),
                ('c1restr/flip_c2_16_21.csv', '385f611b801e9a380bf12c8c02a885e7b5f58e7f8e742a17074f75fa9979df30'),
                ('c1restr/flip_c2_1_6.csv', 'd3174ad771a2e6660b0e5a358449fd05c2712d6ef0f820f134561f3fba2159d4'),
                ('c1restr/flip_c2_21_26.csv', 'aadaccbb6ffa2f61ac63a3d8d68335bcc5077261202d0b57efe6797c53f98327'),
                ('c1restr/flip_c2_26_31.csv', '8611c76619830b3d2045f3ea1f1edf34da85cfdfd08322368cf3dfdbd136eccc'),
                ('c1restr/flip_c2_31_36.csv', 'ac7653e7ac4916d15f495750d1286da6b5ad974f52882a9c7a6bf77f433404d3'),
                ('c1restr/flip_c2_36_41.csv', 'f7e52aa07a68064932137cfdde4e45d16fc1a49e7d509999063bcc9f6bcb244e'),
                ('c1restr/flip_c2_41_46.csv', '674cebfe9d7a907a0371c90c8e5648a434eb44a80f1e3883bd0e1a9db6705fd7'),
                ('c1restr/flip_c2_46_50.csv', '09eafcc039107d144a903a4ce80524067f0386b9ef715ed068efa077a83ee0ef'),
                ('c1restr/flip_c2_6_11.csv', '6325f6897c11df85140abbb1fd31c00244f6c1638f03c7c0b579cbffbc7e9dac'),
                ('c1restr/flip_c3_0_1.csv', 'bad36dd65f45e9112f5d6f1800aef6c8065e2eb3c30cda7c8c0791b25d2b4467'),
                ('c1restr/flip_c3_11_16.csv', '8ba61773621dcf8cf5db849e0fae0758f07cddedf102291776be0548df4ad11c'),
                ('c1restr/flip_c3_16_21.csv', '70f6a73f20c69b5d82bd543e0ac75d56306b213b4799486e5f272f72f1230684'),
                ('c1restr/flip_c3_1_6.csv', '4ecda85910132d946a0bc6e48455d6881a93d6063b143c7e80b3392766bd82c7'),
                ('c1restr/flip_c3_21_26.csv', '78eb6895d4694f3a1687b6f083c953e5d2314f6579671ddd53f935ac1933047e'),
                ('c1restr/flip_c3_26_31.csv', '3d477cfc701b4af6af8b11aa14509dd6599514b5dd24b37b8256d1a2b77106d1'),
                ('c1restr/flip_c3_31_36.csv', 'edb35196d4d45001723601b7d7cc2d8b4dbb984386bf4b8e9c5fb3c9848ba476'),
                ('c1restr/flip_c3_36_41.csv', '0c22078c0b6b6b24afee8bbd767daa378aa86c764006cac63f1cd1f145a0a21d'),
                ('c1restr/flip_c3_41_46.csv', 'c2ac23e12cd77d85c7315ce5d1a53ad4b15c7fbda91fe5a29187c3191de96e40'),
                ('c1restr/flip_c3_46_50.csv', 'c5600a11fa363498385a8ef2955e1842c7ee3f0188be6e65e428933658024ca0'),
                ('c1restr/flip_c3_6_11.csv', '63f0498df0b982270831ff6b8e7152f8796c1171cf5156523b8743b196addc92'),
                ('c1restr/flip_c4_0_1.csv', 'f240cf56b70df76cc953bf5e69ed7d4ad00d1c9f3ca9926183e0b3dd5675dbea'),
                ('c1restr/flip_c4_11_16.csv', '72f2c9f79b31234d4589f1cd13e8903e15afcdc4bf314c4a2403cdc3ee02649c'),
                ('c1restr/flip_c4_16_21.csv', 'a70ed2d765073803fa27f39758e791ce1057af2b203b01d9d270ccd712ad3b32'),
                ('c1restr/flip_c4_1_6.csv', '4ac632c3f45f41a44fbe09363fead571e91c7921c6b7bc2a3413510b270d66cf'),
                ('c1restr/flip_c4_21_26.csv', '235c73835b2856c8d3f7eef3c3ffd182c24a14d42ce3a948361375bc8bae8c24'),
                ('c1restr/flip_c4_26_31.csv', 'de15321705ff5a5f51964ef835bea2b782490eb532bfa41045ecbd036e77cf87'),
                ('c1restr/flip_c4_31_36.csv', 'c9fd4e62a18c3050911039aa6a65377e30583887913ab94304254c2b707b1929'),
                ('c1restr/flip_c4_36_41.csv', '01ab1c213477125cbcb693082e89dc8bf9653b586f648c93b993757219914fc6'),
                ('c1restr/flip_c4_41_46.csv', 'b04231bb8a04630d17c727b1e11e41b08eebb4a61a807a303065e54d0fa8f072'),
                ('c1restr/flip_c4_46_50.csv', '4f5b3d16ae3b317b4c01e28cd32714e399c0ef07f85c9af48ba97b83415c9b98'),
                ('c1restr/flip_c4_6_11.csv', 'b166371a58498fe82891ac376d2ac2bccaeff7e36623a6bf52a50e70cd681676'),
                ('c1restr/flip_c5_0_1.csv', '75c218bc4e39ddd11e4512cfa5a4dfcc75abf44209b27029f4e1f7ce7752c82c'),
                ('c1restr/flip_c5_11_16.csv', '1ee515ab8893336d39b28bec13890f6dd8ddb903bae7036be62053d307f8098c'),
                ('c1restr/flip_c5_16_21.csv', '4ebbf3daf13a4ba38eee2e11ad704d46612cf67b057c10d431380b22f256248c'),
                ('c1restr/flip_c5_1_6.csv', '7a84bc6d797cef717bb5172d869a4726ffa404aa40dc08e3095cb8df4d562b83'),
                ('c1restr/flip_c5_21_26.csv', 'c2499bb40ef8d78e3986551de813cc8f8c670f40278f0b23a1fde4aa02368905'),
                ('c1restr/flip_c5_26_31.csv', 'fa8f6a967a65b0bbfbf2d13bd1c1d19caad5e56e9f8afa9c524f9da8823a01c7'),
                ('c1restr/flip_c5_31_36.csv', '26c60584e8ff0e9e981aec63b535898d39d1c09da6e6c3436c86bd649608f225'),
                ('c1restr/flip_c5_36_41.csv', '1cf8eeeaf0920939d50f7d21cbd7a3cbc49c140fe44795279c70987526b722fe'),
                ('c1restr/flip_c5_41_46.csv', '4b28af5273ae38c6c41286daf073bcd00b64e6910f541f9aaeeaf986e8e8e429'),
                ('c1restr/flip_c5_46_50.csv', 'e3964036c2d325767ea42d8d3bd0e63100b85f5f1a2b2b8fc3380e18459574f6'),
                ('c1restr/flip_c5_6_11.csv', 'fcd3f7a0e00d09f9d815e6e66725350e2fcb5bca3be7af2ce92620c2a2711c20'),
                ('c1restr/flip_c6_0_1.csv', '5a1cc1514a4362d7dc80a50fb5d20ff75a9a33399e0e00c9d8c835cfff2fa2e2'),
                ('c1restr/flip_c6_11_16.csv', 'd7bb63c8ff1e5fccaa14a1d30cd9c185be53e8bbb76fba264fe3e005bec158f3'),
                ('c1restr/flip_c6_16_21.csv', '6e491713044cb51ce0fb9232c3c5c8e61f1d8dc24136647191adeaa3d91cd6db'),
                ('c1restr/flip_c6_1_6.csv', '6864574768bf7d14fd5961eb6449d7c50ee2f49b490ea4bc57e5ab5bf9cd33c1'),
                ('c1restr/flip_c6_21_26.csv', '2951fa4ae3eef91b33a31cfd136360f3cf8b4449e036d16bce1af7df127434f0'),
                ('c1restr/flip_c6_26_31.csv', 'be046a8a08e1a3c112ea37400250fa010c6ecd2fa5a0309529889d7ab3eae9de'),
                ('c1restr/flip_c6_31_36.csv', '854e5cd1cb4eff7aaf2863af23aa65b3a34aeff5894c3742e1edb443ac50cdfd'),
                ('c1restr/flip_c6_36_41.csv', '6f02fad75e1e5e51192f31d64b32d721fba1ad7bae1293544938f7d258f96044'),
                ('c1restr/flip_c6_41_46.csv', 'c157f78bf8f5b5982cafaafa1d9f7974dc0e16399c1acc932b003c67c9f777e0'),
                ('c1restr/flip_c6_46_50.csv', '0aa9b0ab8fb543d6d5bfbdbb722d1102bdc54aa605df52e1e7edf925e00414f7'),
                ('c1restr/flip_c6_6_11.csv', '215e5d708fd3389382a4a43ba4803ba29708583d15105c34ba14c068f7d7e0a5'),
                ('c1restr/h0cal_0_1.csv', '297fa5557255d7771d69b004a5d4db4bda851ac181566cf4b68c3658dbf347aa'),
                ('c1restr/h0cal_101_106.csv', '2c42c47870ed38ff9d0fd3779f1b918fe7fd592c00d63d2b2064fc0f0dd796cf'),
                ('c1restr/h0cal_106_111.csv', '77ee8bc5ed1cf5ccaff0be57634e8be8bbacd0c78887687256afa2bb195f41b2'),
                ('c1restr/h0cal_111_116.csv', '2ea08d3a6f915d8612b1cf409ed06ea08eb5e0878f5e1315cf2a0246e21828dc'),
                ('c1restr/h0cal_116_121.csv', '78eb12c18245a37183ec84e553a5e024247f76bce40c2c05bc4282850e2c8250'),
                ('c1restr/h0cal_11_16.csv', '73fadf68b49238cf4cd5d2e3e27b94b20f730a36194a2e7cf587fe9fb97ad2ed'),
                ('c1restr/h0cal_121_126.csv', '4eab1c5e7a826b66d25ee2a1d9fae8e69b5ef09d3310a89434b19283c4a8377e'),
                ('c1restr/h0cal_126_131.csv', '9ba3697ecb4895ee6c52889810387ef67c102ab1cd455bf6790505bf13cd412e'),
                ('c1restr/h0cal_131_136.csv', '2b0314c79f52302e6c891d1edd5fb4ecbec2c0f503dda92c7b12ce6232bdaa03'),
                ('c1restr/h0cal_136_141.csv', '6fe8a9589cebf07ac900dd7360a979184f7b14c0253a4abe42bf7976d1439755'),
                ('c1restr/h0cal_141_146.csv', 'e7a23b5cce0cd5b7d05476abd46420948a2cd0f323b5cff6bd8e00aab015d35d'),
                ('c1restr/h0cal_146_151.csv', '2307d71751b5cd8f606f7880d503f198b28877ff6252729ed44bdb3915253a5e'),
                ('c1restr/h0cal_151_156.csv', '7a0ec1a895040c747e7b51d4d51ff4fb64faae7fa6c5445f3e0c6b69155969b9'),
                ('c1restr/h0cal_156_161.csv', '126ced618db5e17b5de9e4f828c197ea12b55ee0c91a270e32ec57fd05bcb2ac'),
                ('c1restr/h0cal_161_166.csv', '3972100e4594bbd66d199687fd6d40ca5493f43d0549ad0cd57389aece9d1938'),
                ('c1restr/h0cal_166_171.csv', '98d8a8cf7ca343511b2c38eb5d617b11b2dbe0543f42772e3aa98c0d092a3c3e'),
                ('c1restr/h0cal_16_21.csv', 'd1ec2cd052c189ce18fddf602eab9bdc0ab5258d568d07a376e110de16b12b7f'),
                ('c1restr/h0cal_171_176.csv', '3606f7014cf09919b958276114054e02bbd3f191020d8d6c96a8d137acfade36'),
                ('c1restr/h0cal_176_181.csv', 'cfb208284d1d15e3171349d7b074519df6bddd9df9d08afcf80105463cbaea2e'),
                ('c1restr/h0cal_181_186.csv', '0a5729f21fd71a4d11e5ea58180433d2023bfd009a2419f62501a3aa2c5507aa'),
                ('c1restr/h0cal_186_191.csv', '9d4820f8ad002643a4812b74e2d44d6cdf1b95763899abaf62f0c3b7da679012'),
                ('c1restr/h0cal_191_196.csv', '530710dfc75eb788749d94c293c2879948cca1e26eefb00ee389160c1446f876'),
                ('c1restr/h0cal_196_200.csv', '0ce2b8d8a52a2a76f5f0c1c9ac96a444b66a180ac4f0ec35b27eb8253d132041'),
                ('c1restr/h0cal_1_6.csv', '2958f78cd79e4136fb62bf510cc4c84db145486ba7fe4dab991b6648bc0bca88'),
                ('c1restr/h0cal_21_26.csv', '45ae2f61ff6e75ce814adad099ae80b707655656361bd5d774098d7b9d2cf16c'),
                ('c1restr/h0cal_26_31.csv', 'de8545a5e6d55c5ab5ea760c547d4868ff9aeb2c2f42ae3f9e28fa262ad47c88'),
                ('c1restr/h0cal_31_36.csv', 'adcf7ea4898788e805e6b0fbe0e782076a15459027edec05cd2d4556591657cc'),
                ('c1restr/h0cal_36_41.csv', '715e7239f164cef07d0052278c6e396b99747c87729e758e1cf1fe822a5d9a31'),
                ('c1restr/h0cal_41_46.csv', 'baf10d477764be0d32fea08e54c03c1f22d8bb82a0d2e2a2f0e4d71498779816'),
                ('c1restr/h0cal_46_51.csv', 'ca5a020ae63f9466c24371b111b225985b93b55479516740259751f209c06a05'),
                ('c1restr/h0cal_51_56.csv', 'dfae10da160be7bae353f7df185d212718eb063e8c41ba66fe06f8aa7064dbc9'),
                ('c1restr/h0cal_56_61.csv', '10e2078ecd4c954a54e262da43753055fa720c5fe2b59063accee6a977dd9174'),
                ('c1restr/h0cal_61_66.csv', 'de2e8824186b5a802c2c39d1817edfafef8da88e6e0c265c6a2b4780e39d0402'),
                ('c1restr/h0cal_66_71.csv', '6027e07812f277f93377537b949b10347df0eff339bb4ff7f1b4bc712b946def'),
                ('c1restr/h0cal_6_11.csv', '7af6a0144c0f1711fa52c711eb87e04276804a3b36c0f2688f7f44adaa73de4b'),
                ('c1restr/h0cal_71_76.csv', '9964906a31027743a6f06887ec48986b5550eda06b2997597787e83262e645d4'),
                ('c1restr/h0cal_76_81.csv', '3b4e7867cfd971ff9e23a7dd25056d0fc04f7adef681768004b9ccbddc237ab6'),
                ('c1restr/h0cal_81_86.csv', '7a8d939bff5ccff6352d5872775ba228b31c583b1039732db88c20e568ba56c6'),
                ('c1restr/h0cal_86_91.csv', '7228a15cf5b7216f1664a7daff4a4da92be286dc137697a20c26529b83086f40'),
                ('c1restr/h0cal_91_96.csv', 'f70d410018e198bfe504bc42de8eda35f99cfe91a0a93df24d03cf0d33d07012'),
                ('c1restr/h0cal_96_101.csv', '194635d2b1d3ed008b8e4c4a65f54916bdc104df78c7b7e63c0634e9aea821f5'),
                ('c1restr/h0val_0_1.csv', 'bfe4c7bd9e5e1663e33b6fbc99aab18fec3d17fd592e2dad92a1d298ff312c93'),
                ('c1restr/h0val_101_106.csv', '276e5d52d191a73714bdbb153361ef7429f856a49445bc975345780bb950f1a7'),
                ('c1restr/h0val_106_111.csv', '8f5447267fabd2b72ede9bf2ce50c5e82a0bb56bfcbe67533337f093d12f1577'),
                ('c1restr/h0val_111_116.csv', '240684b36c23638436a3284ad8aa4fad623ef7ebe77f5719f215a6b06ed003b4'),
                ('c1restr/h0val_116_121.csv', '80452fd100f250a188c64009d8ecbb3a1a50b5c45d32edddbe399898bf2d98cb'),
                ('c1restr/h0val_11_16.csv', '1573139b858e4ba52291a3c0d3efb893b62183437d8b15396eb20c7fbe230ced'),
                ('c1restr/h0val_121_126.csv', '332f72e8b0f3b045fbbf6bc59e0f123fae90352d0c0e7c1eef4ae936c5683f9b'),
                ('c1restr/h0val_126_131.csv', '22db0ab2777ce1be9666fb2e9280248a0895730100e788188ff9834d6c4e11c1'),
                ('c1restr/h0val_131_136.csv', '0c8bdd3c4734755146626615aec8cb4833422f11e0c38a3138911c796c544665'),
                ('c1restr/h0val_136_141.csv', '960d0db9a351472ab3f3558c80a43161e90f2121c85f582da2bfc901b1150b2f'),
                ('c1restr/h0val_141_146.csv', '2135f9a8ede739b90fb46d348a2a13f0a9d18dcb5b89556fa87937558748831d'),
                ('c1restr/h0val_146_151.csv', '509c2451128d8aa34927b9874f1424474608d5b90ee8bfb703a51fdc71f88cb2'),
                ('c1restr/h0val_151_156.csv', 'a509860be6343278a570c0a2b605dc070da498c3f4a01fe7f2bc075eb15dd75c'),
                ('c1restr/h0val_156_161.csv', 'df26aa219fd3a1a0d32b1498369f9bf8fbfd57474b0603963ba0c1012872ed54'),
                ('c1restr/h0val_161_166.csv', '0d646134c7277fbe6b03e28cebb5a7ebb1140f2b85c228a890c1cbdf1d82c380'),
                ('c1restr/h0val_166_171.csv', '08b4582ba8f4e4a8355d3ba71e6cd257fc8124a1309b7d90b61355e83ea9a4c7'),
                ('c1restr/h0val_16_21.csv', '824aef5fe5c32516403483c91ca78b99bec7cf0239699ee5cc154853f734027e'),
                ('c1restr/h0val_171_176.csv', '44c9d3bfca7685ca738cdbcaa3a08f66ecd78197586a42d11cd93b75af5efdbf'),
                ('c1restr/h0val_176_181.csv', 'cd799da9e2e5b4f1cb29802e87485fe0330ece9cf9a4df42c02edc6a5c53c488'),
                ('c1restr/h0val_181_186.csv', '34c6e126de0f6898a7df48d5b37c5dbb9c3cb919860838afa0509802552ce7c5'),
                ('c1restr/h0val_186_191.csv', '9abb32943ed73e0ffd0759e19e7f131f18d13495c864b005cd317452a7a07359'),
                ('c1restr/h0val_191_196.csv', '5ab0cf1d73cb3582d3828992cafebc3dc8e90acfe02c62eb869a550472282627'),
                ('c1restr/h0val_196_200.csv', 'bf8bd034245e944a9e97e1caabbd724275dd4f6be2153aadc76e74a214576082'),
                ('c1restr/h0val_1_6.csv', '69f7b765e155366aa935cbdee1839d340fd220e20d70b898fbb79713c59852a4'),
                ('c1restr/h0val_21_26.csv', 'a144c9da2da3a563c4849083b1ab2e59a03871fd97e8fcc89fe329de87138066'),
                ('c1restr/h0val_26_31.csv', '4ce73119e4846b3cb62c6cb6b5593a75c096fe681fc83be33fa2edd995400a4a'),
                ('c1restr/h0val_31_36.csv', 'cee66a37d4e1270b810d523bb1a498fb6f6d02d3ee4599a4f9aa63e081114eb2'),
                ('c1restr/h0val_36_41.csv', '3034bbd27829c6f1693e81dbd0fefc72a17388660a83914d393c1c2677de9bb7'),
                ('c1restr/h0val_41_46.csv', '89be0d0527ac53d092a3d0ee8d9268a2be381063630348feb8fe5ff862fb5a15'),
                ('c1restr/h0val_46_51.csv', '803d2b8d1edae983d5e857964a68c868e7cce93e8905fe14ba0cd9941a7010dc'),
                ('c1restr/h0val_51_56.csv', 'ed3933638a91963201619ca5105a55907538129ebba8f548619c62d33fa00c54'),
                ('c1restr/h0val_56_61.csv', '75f6f2874d780ded9bb0ba8044f9d9a3976177032e73898e9ce928eb00cf1d59'),
                ('c1restr/h0val_61_66.csv', 'c166a8997b44e3681d7fdfb7f5b7ea4c290f70f5118ff908d7c08bee335477e0'),
                ('c1restr/h0val_66_71.csv', '4014f00daca131a750964c10d5489cc4959a565204bdcad0c502e5938d3f3912'),
                ('c1restr/h0val_6_11.csv', 'a6bb7c23114e1f2694915de168872ab012f809b187f3d76323af50a4cc187766'),
                ('c1restr/h0val_71_76.csv', '494c362286f4c6a6872154d7e3b887eaf8b17b896ae3418c017fda6318196640'),
                ('c1restr/h0val_76_81.csv', '423bfb63c9df7fb7538d615a9bf6caffea803753bb227b6bb7d57e117eac8c3d'),
                ('c1restr/h0val_81_86.csv', 'f0b2a05d18a8f4679be6577327d32f9fc8094f9ed84fac18b1aec78445342a6a'),
                ('c1restr/h0val_86_91.csv', 'de47362d69794d525c8b52b47e0a0d02a66a5814541aea4d477e7d6a9bf11543'),
                ('c1restr/h0val_91_96.csv', '8de71789cf3e8930456cfca41f53445575bafbdc8176beaca5ba6d630a6bdee3'),
                ('c1restr/h0val_96_101.csv', '605b66cb23745059ee72fd5bb60d82bca56d0a6061a08c36cb9aa5c3440fc643'),
                ('c1restr/stable_0_1.csv', 'ece504d7cf20f0cf4db964b0fc31eb42f8c0d96e1578e9c99a18c811ba7bba26'),
                ('c1restr/stable_101_106.csv', '23066c3100ec54af1d2592ec0df661a6ace579d84088acfe7c3ff628477b063f'),
                ('c1restr/stable_106_111.csv', 'f5c147638b6952ceea58bf2b282c1961f02e1c7898e3b70f5da0bde5a8ac7335'),
                ('c1restr/stable_111_116.csv', 'a97c22dd5f02f9dcfad3a9a1a70d349d5a612d1d5adb180950c2ea3b7aa485ae'),
                ('c1restr/stable_116_121.csv', '9af2ac460009780a3d3e7049de8eb59e6eb4629129e2b86c4ff61ecc3cb2d278'),
                ('c1restr/stable_11_16.csv', '08b8ddd2dc617f33af4dfa778190f003b9cc1827760a12e98f0ec926154aa6e0'),
                ('c1restr/stable_121_126.csv', 'fc34f7c9cf8e071c5c0f5be4342ee9a763ecbad007be8cf0ca8b1452ef7b2b80'),
                ('c1restr/stable_126_131.csv', 'dd9e4aa13dba2284199f33f57018c06a57c61abdf81b8232461fe0d7cf367e8f'),
                ('c1restr/stable_131_136.csv', 'cf80d561b38a8745756878e5db7228827f215e6a570c001c23ab4ba73e528008'),
                ('c1restr/stable_136_141.csv', 'f02a1c2e5fa20a5ba404ff255e3307231c2f33da72ab96d0917b138e9a19c68a'),
                ('c1restr/stable_141_146.csv', '0b1528c25469a180603b10c9c8fc17b2dfe9d8e0d7ec062f8869f70bfe9d39c4'),
                ('c1restr/stable_146_151.csv', '0ddc8167c647ee74094a826fb8f07bc9a3736924d5f3920956132d73e1fa75de'),
                ('c1restr/stable_151_156.csv', 'fa3d4042a14ae2fb8b4a2e48b7544493aabafde72c51374a803ad5203ecb7862'),
                ('c1restr/stable_156_161.csv', 'f3acfaefd79337c1a6db5d2878fbb3ea4d6cec2c45a19147f5870972f54c2085'),
                ('c1restr/stable_161_166.csv', '66778dbc5d338eb9362084f0f25c858ad4745a2593ff1bcff40a482f592ae02b'),
                ('c1restr/stable_166_171.csv', '0a974ed2a50b74636141afdb13cb6a2038183a954e8342d430f879aad2afc6bd'),
                ('c1restr/stable_16_21.csv', '66ec0d23f5e206572c96b25f361cef9819be8f1628d590bec038726c24892787'),
                ('c1restr/stable_171_176.csv', '255169efde9a65f88d811be3df8d53717bb67aa9a2ab5ef1917c4be4d9cf8fe8'),
                ('c1restr/stable_176_181.csv', 'e23bd9db479db17e4991a91c02547e56e1fb6526f172c036b0525037d9c65910'),
                ('c1restr/stable_181_186.csv', '33ed77abe46c5e2668743eb31444cd125c0ae9dd704b0259090da4f31541c7e7'),
                ('c1restr/stable_186_191.csv', 'd78285283823696230e3362e61a5d565a34dc63c14c3d8d482214596c23fd544'),
                ('c1restr/stable_191_196.csv', 'bc20ac6b601ea2cd4b63e7c9f9df669327b55e54597de3e9ec031a460a2f59e0'),
                ('c1restr/stable_196_200.csv', '5e580c0590596927553d26063f8a392a3b9bea8c4968f3e5dc12b57ef44c1956'),
                ('c1restr/stable_1_6.csv', '2266c19f64075d0f53078d8fbe76c96dd6e1d3e5d48c4b703d431d58280bf57f'),
                ('c1restr/stable_21_26.csv', '8f113d2842d73058f1fc1a058d3e673ea6bda27c01ec560945b9faffdbde42bf'),
                ('c1restr/stable_26_31.csv', 'c7a6ed75efbc93c86e6a094acd93c1b820c5199d31610ebcc4aa0e464d72864c'),
                ('c1restr/stable_31_36.csv', '3eecd54b06d309ce823da464c8eb5df92df763834b59e8dc42543e6b2c9d8087'),
                ('c1restr/stable_36_41.csv', '9efb6c203fce2e1c38a743acdd5b68271a8c3c5288f57b4c6584fb51b3a23f7f'),
                ('c1restr/stable_41_46.csv', 'fdc63ba66b4ffb2126a4c2ffc57cc1454445eb85f560f1e35f088a98939f3cdb'),
                ('c1restr/stable_46_51.csv', '3ad3d97914e04d5e9f839046b7a6a4670dcc95337fb5f5dfddddf29dd58b2ef6'),
                ('c1restr/stable_51_56.csv', 'e0dedff4e36f346160f3304e1f7f0d88d4228b63510e94c6f2b6a2949e4479ef'),
                ('c1restr/stable_56_61.csv', '81702386dc1698f125d62e25d3eb98bcb398b968a39ba960bd259cabee29ec64'),
                ('c1restr/stable_61_66.csv', '707efe80ec0d3bca63514b2251bc0bf8a2986ed1493a48fbdb0ae06068164aee'),
                ('c1restr/stable_66_71.csv', '069bbcd1a7d3af489d06d57a7f6c10e9813d3bf0dd068fa541fea609d0ed1879'),
                ('c1restr/stable_6_11.csv', 'd8efd10bc942c8342d5dbec1b684f6fd3fce8ea056517941b8756b8c050d2eb1'),
                ('c1restr/stable_71_76.csv', 'f3a927c680b78181e23f7683f2e4cbe9a0023d107b9ab87172313927afd1a739'),
                ('c1restr/stable_76_81.csv', '36f7ebe2099659468e4194d27e3caec4d40052515afbe257a149b2b003270b85'),
                ('c1restr/stable_81_86.csv', 'fcdf41d1ff20c38cbe7f2c86b1e10bdc0171cb9719afcb47015bbae8f94cdbf2'),
                ('c1restr/stable_86_91.csv', '2b46d1f69981017e1c2819b52ae430917f5bbd22a371ace770ff89d1b27d0fd3'),
                ('c1restr/stable_91_96.csv', 'b5311ceeec72339528301809c3b9796c1966e6ccbe32e2ec34c725c2802a7b86'),
                ('c1restr/stable_96_101.csv', '4067e7fe5ab80472a71ae66c8c07af1a99cbacac3591a671f2f53f860079b095'),
                ('blk7/flip_c0_0_1.csv', '96ddc32a7a5555c6f372159f7af3a455006a0b6ddaeb1acb7c0d5d469637fcca'),
                ('blk7/flip_c0_11_16.csv', 'f52fefbcb87dfc143a2978ea779b6f3dde38f6138531c95dab43cf4cd9989696'),
                ('blk7/flip_c0_16_21.csv', '9cdf2e84539bf0c61f879b73104b1a0ff395ac8df6e1ba63507702b02ff1ff74'),
                ('blk7/flip_c0_1_6.csv', '51fa320fbf0641e2eb641f018df3d9a5529ffe805eeae4f31606a001eb0172f0'),
                ('blk7/flip_c0_21_26.csv', '86637064f1bd23578c45c5962bd8561d5aff9b851780c40f5fa5d7396eb3113a'),
                ('blk7/flip_c0_26_31.csv', '8082bde203fef467e0c68226aa0a2d9b10205226c0e361f781a7e2a4dcbb9706'),
                ('blk7/flip_c0_31_36.csv', '304af98ccae2f8dc6590d8840fb6b428cb8af1b3f16128d68d871b8c52472f73'),
                ('blk7/flip_c0_36_41.csv', 'f0947892f706628fb9fd272f41d7e39f65e560de6886d55c1de2c5e2cb365b0c'),
                ('blk7/flip_c0_41_46.csv', '05d9994120fe71d2aeb524e1fa08a785cb905a6859bc711fd99f6f03c0dc5aea'),
                ('blk7/flip_c0_46_50.csv', '470f299277c3a1e94eebccabe4e2004cbaa871f71707b366ebb27b1c787d1f89'),
                ('blk7/flip_c0_6_11.csv', '9616a1e6d5d9e522218618e50bd00d256daa90ac9c76bcef09482f1ecad155f3'),
                ('blk7/flip_c1_0_1.csv', '769321eaf714c961f112ef10bb2b97762fc4600c84d45922adeb48c715622a4f'),
                ('blk7/flip_c1_11_16.csv', 'b41602bb8afea454fca0f7088f9424bc6c634a9ad3091978d17448a3899d8ad9'),
                ('blk7/flip_c1_16_21.csv', 'd9822365295c5b4c16d9b192a416eede238bf974e470438883bc9a2f5bc34125'),
                ('blk7/flip_c1_1_6.csv', '013404402a8f331803cf649b34a5e8eead66d5dde217c1766f116c33a17c9157'),
                ('blk7/flip_c1_21_26.csv', '7ff005400d6ce9395585c29661b8fdc74aab7428da30269af695825dff0a9ed3'),
                ('blk7/flip_c1_26_31.csv', '6c164226e86ffbdc450d33e12a12f712bb10bb930fc583c591ccbf5ea69f04ee'),
                ('blk7/flip_c1_31_36.csv', 'ca4a5b68736c64f32c417f382ac53e401dc8690ef6b682d6136b61c38d773ed8'),
                ('blk7/flip_c1_36_41.csv', '18c5ddc37cee9e747346993a161fb7066d64c7852557a7f12f4a535df8bddd63'),
                ('blk7/flip_c1_41_46.csv', 'ef4ba10e8ac413541564cf4bf944b75c1cd2354ae14db277bfc64287bc652633'),
                ('blk7/flip_c1_46_50.csv', 'd0f81092ae358f661fe17bd02b9edecb82b322f43f83d9c95d99e81db1a4f6b9'),
                ('blk7/flip_c1_6_11.csv', 'e7f7b49de380da69b8392fa7c72ff0d8386b999b3278532600209fd7577f1d83'),
                ('blk7/flip_c2_0_1.csv', 'be753e6c118ecfb2cbc7fcd2a338142e7a0ed24f8482a55ab1028a6c93559b97'),
                ('blk7/flip_c2_11_16.csv', 'ebf768ee9bcfc13fe266995fa2c4ade4b2d7c16295dc7501c1c63402ab8f2da6'),
                ('blk7/flip_c2_16_21.csv', 'c6ee33fbc04c33b1311c950807a65cf9ed667a4a1d2d97fe322db91d2d5bcb07'),
                ('blk7/flip_c2_1_6.csv', '8ed101693958345ed6be653ab78a3c3b346a6af548dbcaa470d242e53b842a11'),
                ('blk7/flip_c2_21_26.csv', 'db4b6abb0b2efa7e669e62180bc514ace293206183380217a1f33e21f006dd84'),
                ('blk7/flip_c2_26_31.csv', 'c57a2e9b33199d8182b96ad3dd04c28cb17c266351f2c21cf62d3fcd0587be9f'),
                ('blk7/flip_c2_31_36.csv', 'ee322b7471b810a2a972d59af3c2ec7d5119ede16d197fd30d48f485cb9bd627'),
                ('blk7/flip_c2_36_41.csv', '61d5e7faee040fb9f53f21807252cd913cc1b3fc3f9d26c1114a5341bd5a0712'),
                ('blk7/flip_c2_41_46.csv', 'd61fa76531bd0ee241ec133102997990ea29fc0a16eef8849f142716838694fc'),
                ('blk7/flip_c2_46_50.csv', '246a674010aa80a192281199ffc4f965775c054a1b8053547889afc4a12d1d5d'),
                ('blk7/flip_c2_6_11.csv', 'b6c803234c9fff7311d4cca11c12d92e5e0610f69098350ab8186935b0f80c92'),
                ('blk7/flip_c3_0_1.csv', '2f7c973a3e36d1bb4b9dfac3f89c2fcee05e186952332cccdd8879afd8ddcfda'),
                ('blk7/flip_c3_11_16.csv', '48f78db3ca0b1f55027b62e700dd171253ad7269bf8cb6d26cde734fc2495fc6'),
                ('blk7/flip_c3_16_21.csv', '07951afa32d1b45d2fa6b7cf1717a6e8eca325e81697c6334e06989f8fd9fdd4'),
                ('blk7/flip_c3_1_6.csv', '020fb7c1d9c2c83b317e5e192043103279690d61ee3a966a8ea366845bf54d46'),
                ('blk7/flip_c3_21_26.csv', '1c0f74f5da01d629c7e3f42c78689593c9fc50a296b4638b76239725025ec429'),
                ('blk7/flip_c3_26_31.csv', '6c6c11f0c1b1d1522720e881a6894e0ffb2b965578965f452cd682aae1ece7ff'),
                ('blk7/flip_c3_31_36.csv', '0d150e0d7919f6c0d5dead58229096c0ad9d328ee26a9a34422a1d214b872f91'),
                ('blk7/flip_c3_36_41.csv', '3e1d4af2fcc969b54c94119984f04d0ee8f94cfe1f942512ecf0591aa5d15ca5'),
                ('blk7/flip_c3_41_46.csv', 'd190f600d49152e9012e9e1aae82e99aca3f07b1c9a861e9f418a301315bb820'),
                ('blk7/flip_c3_46_50.csv', '63d260ad488eba254f52311ebf2a0b367d7cb3692a59ab0322e7bab1d505dfc5'),
                ('blk7/flip_c3_6_11.csv', '3dc3670f42ff62bd365f67e0f509bd6231230ed148341849ffcca1459333a5e8'),
                ('blk7/flip_c4_0_1.csv', 'db7c56763c7bb7812318c56712d8670e333b32110c9910b6c336eaf41cbb53cd'),
                ('blk7/flip_c4_11_16.csv', '76c8922e7bb04dadd33d2a4b76139700e13e7bc9432d0edbd3948bfb5a7b6dad'),
                ('blk7/flip_c4_16_21.csv', 'da2643be2e416cead289d5ab4e43750729a21186bdaa2aaa55430a42975784ba'),
                ('blk7/flip_c4_1_6.csv', '163f4771400adaa5e8d67d22ed0d9406a15a5fa386f20d353d9352e48f64f199'),
                ('blk7/flip_c4_21_26.csv', '41d2255b7499952e6fff46528bcd5a9149d86ce6976a52914fcbb87e20c99e7f'),
                ('blk7/flip_c4_26_31.csv', '851275fedb4dfe7809f3c9a1546061654bafd2cf83f1b03439ddb66947d74cec'),
                ('blk7/flip_c4_31_36.csv', 'dd83e5d0f43cb096f5df478cf559ef152f92f1973455e12e4d6258f2193f9b91'),
                ('blk7/flip_c4_36_41.csv', '80ce979fa413796c68ee00f234fb98b45e69ae4b22eb14cf5961cdd7cc5cfd82'),
                ('blk7/flip_c4_41_46.csv', 'f257271a423a3c331175628dad1198c2d332400859a2be1af7b4712ade5439c8'),
                ('blk7/flip_c4_46_50.csv', '77fc9410c05610e51e3bdae6d6f97bbc199f324fbb91ba918fd90f3f70fa1c30'),
                ('blk7/flip_c4_6_11.csv', 'e4ced6281369afbc728b363ce884e7911e67d292c49576507d4ff2cfe81d60e9'),
                ('blk7/flip_c5_0_1.csv', 'ded2e52954409b6b5507a3679341639b77e04c32af773e0a74b807fa8c7cacfe'),
                ('blk7/flip_c5_11_16.csv', 'b3b1a5bab85478ea97e24a61b940cfcc3024818996401d9a1ffe00940fbfa44b'),
                ('blk7/flip_c5_16_21.csv', '2873e4f97ef9a481b45b908569f0acd9716bfae497b8006e9c71fc39320bfb69'),
                ('blk7/flip_c5_1_6.csv', '0ebabee94b61a68e91c7cd67d86e379aef8fc80992d10777525059f47b27309e'),
                ('blk7/flip_c5_21_26.csv', '6e194f64b096653ffeae1ff8a9fde9ed26818fb56fb892bf7d1f26bd903950f8'),
                ('blk7/flip_c5_26_31.csv', '8f24b52af6bd2d8bdd2a677d6489a43c1799a9d7c0cfdfbbf4b7cb3f48670b70'),
                ('blk7/flip_c5_31_36.csv', 'f1db1a27dd5fc362559d8a44fbe108ce76efe91e4cecc50328778f6a1dac2b56'),
                ('blk7/flip_c5_36_41.csv', '798fa768e8d088a57537379e0e5203c0cb1f1b10aa2c744aac0c4828a231f421'),
                ('blk7/flip_c5_41_46.csv', 'f6daa33d0fc3ff9358771c70735c428465d43f78fe17ac8bb1f12d28f7f17798'),
                ('blk7/flip_c5_46_50.csv', '89a6838f291dd110ea53f22ba2e0d0f6aec3ecfdea1adb62ea1f7fbb40f8f840'),
                ('blk7/flip_c5_6_11.csv', '88b730f4ba048c35160fe1bfe026d4b6ae5a84ccbed0b5eee5a49d29dd2569d2'),
                ('blk7/flip_c6_0_1.csv', 'bc3503a4f660a48755a5f9f55cc0d2232adf8111349ccf7d13e61dc994e236b8'),
                ('blk7/flip_c6_11_16.csv', '2a59c9f730962c1559188c797ef7825aa5f4eeb0974c282b9ba6b16d4dacc781'),
                ('blk7/flip_c6_16_21.csv', 'ff6e205caf3bc47265c2ffc350398400704a461a87a2ca76cb7290c269a89f9d'),
                ('blk7/flip_c6_1_6.csv', '744d91e010c282b181670b0fb904c6892ae13877870fefdd11158101f99301fb'),
                ('blk7/flip_c6_21_26.csv', '976c987304c61b5f71337ebb9c7b9fd4d9c45242a0804c6224cacd90ab976288'),
                ('blk7/flip_c6_26_31.csv', '050a0c8a187604c07be4de115b9a57e995fa166a3cdd609cf821f9c140eabe2b'),
                ('blk7/flip_c6_31_36.csv', 'e9178686b05bbe3dbe3ebcf61bf24a47a161780c2fac6bccfaefec452b4a2a7c'),
                ('blk7/flip_c6_36_41.csv', 'c2b0f39d76fe794f68ccf562de687935a9809568b31e5b8faf41d9aeb5e167e5'),
                ('blk7/flip_c6_41_46.csv', 'a98a5455f6014690550aefc0aa4cd31e1fa689dc961834d0bea579f24e9846a0'),
                ('blk7/flip_c6_46_50.csv', '780741863855d469a7e35feedbdea17320289350f5c2e338d12d54482dc350d8'),
                ('blk7/flip_c6_6_11.csv', 'ed2d97dc4ff22a1eb1570cc1edffdc5167b2254140d99091130840536ac41578'),
                ('blk7/h0cal_0_1.csv', '09d83e6c165c6b47ba586463acc75258648a546b57efc18fc91c1a035c84ceef'),
                ('blk7/h0cal_101_106.csv', '02ee363a72ca5bc1849a42f77a114394a826d866a4dc931cc52eb45951c60fcb'),
                ('blk7/h0cal_106_111.csv', '17c4dd571d46919061ce25669a456d74dff01062c0887954b171e3954603a826'),
                ('blk7/h0cal_111_116.csv', 'abc5012159e7108cbe9bede72701b4ba69b5deedda192747fe0cf5b7c6cff239'),
                ('blk7/h0cal_116_121.csv', '699737896ac68a6f05048120e17c2bd0cf643314fa82e4317af2dcf0966f788d'),
                ('blk7/h0cal_11_16.csv', '87063f7650d11879deea35d297908f972806165331c0e41ad00cb8c1b19ae92a'),
                ('blk7/h0cal_121_126.csv', '0223a310553c43856786255929f5228c035630976564af529e87bd2c286d7402'),
                ('blk7/h0cal_126_131.csv', '89b376dc8aaa7aeecde0f8964bce46da81a53796256476e1b25fce35952b83c0'),
                ('blk7/h0cal_131_136.csv', 'f0d41bb2a3eaac4dc90733883a0e9408c9d24b93d04acc6b8b62df7647ac1907'),
                ('blk7/h0cal_136_141.csv', '1c540d879a5fe8c419490131d3868b0593f6a3c9c9cf022bf56d2720556c891e'),
                ('blk7/h0cal_141_146.csv', '60e7a69456e9385d06a90106434000c103998688c7aa7e70cdf25cbb03a868d0'),
                ('blk7/h0cal_146_151.csv', 'f146964314ba174ee24a149d8f370b3466084c2e8e0421c8e6f192c336682b59'),
                ('blk7/h0cal_151_156.csv', '7fa8ba277a38273459135f818de200af21001680274c6e23db07cfa3206cc85e'),
                ('blk7/h0cal_156_161.csv', '16b136b35ffdd01a96d7868155902da75a870142972b292786bd44b77e5ee888'),
                ('blk7/h0cal_161_166.csv', '030464c5876e29b32ff3dc2ce2f0d1259cf5b7e71b53b1fd3276159127496a9d'),
                ('blk7/h0cal_166_171.csv', 'a0b16c1b32a798504782b57ed3c8ea6eaba931d322a982cd699fd763c7221c63'),
                ('blk7/h0cal_16_21.csv', '0df1d3bb3ee1782d69f736c2a98da07faaae4b44ad8d0ba329c7d537b98c98f9'),
                ('blk7/h0cal_171_176.csv', '3a2eba6fa07c4a26a324b20d7e3ed849bb37d3013ab0c5fdcee7739dd557723d'),
                ('blk7/h0cal_176_181.csv', '69ff462cb42607dab6ea1a505063145fa5605bb7e83556ee179a421d02a65494'),
                ('blk7/h0cal_181_186.csv', 'c557ec7546046520fc60e9f0cd89ef7500f70c544d5880b8eeba366453cb81ca'),
                ('blk7/h0cal_186_191.csv', 'fdfe0be957853ba9113a21fd108d8646ce77ef48d3b8c6d3e610bbac3f49260f'),
                ('blk7/h0cal_191_196.csv', 'b16b80ba4b2dd2f4e037f218a0da86f2be832a2ea97616c4225a3bed9b1eaa57'),
                ('blk7/h0cal_196_200.csv', '6c2613e8a00fe0fb970ee04366b047241726c67e68318bfac6d3b6b4bc93c7c2'),
                ('blk7/h0cal_1_6.csv', '7267744f1223a6e65c2972b537f2b404295bd8ee6a29e7371d6a75b0f3707118'),
                ('blk7/h0cal_21_26.csv', '0e36b272a290a9ac5206557b6087a72c067cdf5c3c0de22109417b5463847d63'),
                ('blk7/h0cal_26_31.csv', '1441ae813eda8cb4ab922b34098166f0ab69807ef77b608344d83a7d099a4409'),
                ('blk7/h0cal_31_36.csv', '2d947cb3520f3fe7ba981bb27116295a70c3a97a755f7e63099b62b26e7badf4'),
                ('blk7/h0cal_36_41.csv', '4770b6b6c01e4b662abcdd37ced66cde412665c1fbe98b948f717ce0145ad747'),
                ('blk7/h0cal_41_46.csv', 'c2615eadc7c6732aa35de244cfde6618ce64591480a0607c5eb4b3e1ad27c2c6'),
                ('blk7/h0cal_46_51.csv', '7ce72a42079e8a4a48667307b9d888420eedf45971ad6d466218d40539ef3335'),
                ('blk7/h0cal_51_56.csv', '8f18af97d0186cd8c6b7231b5cbe114b135aa20dc9e0f5b5b39d2fa9487079c4'),
                ('blk7/h0cal_56_61.csv', '4e83e196ec1c434f0d10b8261271087cb78bd1ecdabc1a72726c0dc0952b2f0d'),
                ('blk7/h0cal_61_66.csv', '411a6b8771e623d947c0b1dc2de9950070ca4a7da8815504459cfb86c73e127a'),
                ('blk7/h0cal_66_71.csv', '820e1a5fe2eafa4693f312a1f84825a4f490e974749b0ef5516261a25ad89341'),
                ('blk7/h0cal_6_11.csv', 'a423c1ed0b3f170c80fb1cac26370c13b1b5ef4d93bce221ff71d1de1086793b'),
                ('blk7/h0cal_71_76.csv', '08429c5190e851e1cd58455b162fc1942ab40eb2f2d86395b34dbddc890fc799'),
                ('blk7/h0cal_76_81.csv', '173aeda72197e31a9e3ce7c5336acdd6cf46c3d2eedcb925a0b9d87ddc062553'),
                ('blk7/h0cal_81_86.csv', 'f0edb1a9ba08c12a41009a174dde28ed1913c37becb20b4e347b9e5ffd2999ad'),
                ('blk7/h0cal_86_91.csv', '45e2d3516883df95e964fb4c6966e2fa35554c2fe047598f228516de7f553beb'),
                ('blk7/h0cal_91_96.csv', 'cfe65ee57e1d2a77754ac2ff695aec0cf1da1f07ed55a700b8c9569ba8e4ffb3'),
                ('blk7/h0cal_96_101.csv', 'e788d820e27867d6337f0f3ba39c185e55540436930b3996dd0182bb9774b1f4'),
                ('blk7/h0val_0_1.csv', 'c293f98750f03a7d50b6573953f779d9830f0509e51c74cf36a83346668e2b0a'),
                ('blk7/h0val_101_106.csv', '50f3fe5bb04610f3a02bb2ed79a110cb95fc86f8a1f876dfd171f28ff023aee9'),
                ('blk7/h0val_106_111.csv', 'a6c18a3bf4c867d7c9df2649c7d2a3746976aaf3f97b23f5e98eb58afc0336a9'),
                ('blk7/h0val_111_116.csv', '26f2e08ad32bf84760ab2f4b00183414ed7dbfc4dcacdb66f4391e9f98642ba4'),
                ('blk7/h0val_116_121.csv', 'ee22d5d767884c012852513e6a0f2e1f0fc732530290d3d76412a2aea8058990'),
                ('blk7/h0val_11_16.csv', '87fe6f02fbead156691739200efee456a3caf1f801335050c128e92b783d29fc'),
                ('blk7/h0val_121_126.csv', 'fa8e6dcc609b46a63cab603a3e26d687db8b464c97896359f9611fc8e40bff4a'),
                ('blk7/h0val_126_131.csv', '04d6304739c31c2dcc55cca2d686eb54093d606583f774b199ef56da8dd86117'),
                ('blk7/h0val_131_136.csv', '23f78d13a3d6977f07e5c17a6182382199b48d6f283b9a618f291be47d2388bd'),
                ('blk7/h0val_136_141.csv', 'b35e67137248b0006acb71df2e10429043d4fd916e1569aa11f9fdf5fe45ad25'),
                ('blk7/h0val_141_146.csv', '210cadcd137eb0fbf139be58ca7f86364398d710c00216c1b5f593c2010a7013'),
                ('blk7/h0val_146_151.csv', '1c7ddcda1082f6919a7e950bcc23c417320c3ab7845578555b378ecdaec0810b'),
                ('blk7/h0val_151_156.csv', 'f6f9990a2919e4247e43de772969b57b97ca32d172e28cb8b03982b802f07769'),
                ('blk7/h0val_156_161.csv', 'd511737ee382ad050af9f7c6924e446cb9e01900cd58dad114dd0f23a147f2b3'),
                ('blk7/h0val_161_166.csv', 'f05a03b6a0fef2292444ddac3e14d1525946e099bad69965df02fdae25120e25'),
                ('blk7/h0val_166_171.csv', '715fd6a60e24a83264d76062f9d440f0e081d01d4984ed33facd3cec5c1ad16d'),
                ('blk7/h0val_16_21.csv', '24f6db520f8bd3827f4ae7621e46ee52aefb35c89bfdd75323f9b237a4a03214'),
                ('blk7/h0val_171_176.csv', 'eed84883cd0292e2fbb4d935da146fa9b62b5075fdd9b19dedfae1189a4601a0'),
                ('blk7/h0val_176_181.csv', 'ab28ba4b2f803ddd86caa1c1f5886f5d783f021727d3411e15c59f1e9fff3246'),
                ('blk7/h0val_181_186.csv', '906b287d9d99b311ce917562729a13f9f1d8a7b7f2bfc6b5f92c2ac67ecc9cfb'),
                ('blk7/h0val_186_191.csv', '6d10ef91f3827cdd95ff43e7a4214c8980ebec09d62e7cdb1f1a0d4c2565a9fc'),
                ('blk7/h0val_191_196.csv', 'd9848b0d4a78b01cd340f867398fcbaf6f85c25cfba15bcd14b02d32130194d4'),
                ('blk7/h0val_196_200.csv', '8e5737db5bbd99931b94bb9e66abddd26b804378004c6ab86b52bf03ac305749'),
                ('blk7/h0val_1_6.csv', '7ced1796300a471199f6f46e505fba04c8ee71e480394f5fcfd9921742978107'),
                ('blk7/h0val_21_26.csv', '36ea9662f8f5e84b7b6ec409f41cb69872a234ffd834cbfd5a361902ee9c2ebb'),
                ('blk7/h0val_26_31.csv', 'c79853c30bf7774d2aaf913ace2e73b84a44492d99e48ea28a7d6e920551b88d'),
                ('blk7/h0val_31_36.csv', '4ca8f06669caf4750653926156aa1c3d390be14949da14b0d4eeec903c23e77b'),
                ('blk7/h0val_36_41.csv', '497b15e376228c7477f6d3e1636cce5642c8d7fc092e088ce6bde1e46b491fc3'),
                ('blk7/h0val_41_46.csv', '0ff41dd4dfaf0f4a5d7c4475fd7117e70d668063fd7e5ab9da2599d7a19ce604'),
                ('blk7/h0val_46_51.csv', '938c0369685083a8e30354b171051a23cf484abfa1fae9f058dbbcd34e925e8c'),
                ('blk7/h0val_51_56.csv', 'b31fa5000428fe103d3a628795e4d646f7d58b77386d730b148fa9c55f2dc9aa'),
                ('blk7/h0val_56_61.csv', 'd4306b06973b10f582e449059ee58d2bce8d3a6034da07591e005a75f9800100'),
                ('blk7/h0val_61_66.csv', 'c46ea01fc88e8f3b73dd27b0204200cb5c0c1a2b43425c9b90a1380edc96fcbc'),
                ('blk7/h0val_66_71.csv', '8351ea1156710ac8c30bfe42c9ccb13ff2df4f06e09ea66fe4e2ed6ef3e16bca'),
                ('blk7/h0val_6_11.csv', '63a8189edfb969154c9ead7f642006bbbf0756f959f59a906d0342803b3b16dd'),
                ('blk7/h0val_71_76.csv', '67ab0de75a031ffa8773e406742b5d22cbaf9beab7ce74ca0b2a6cd0dfe799e6'),
                ('blk7/h0val_76_81.csv', 'f284523fe48276db36dce9285628557aad5c726f7d6b37a495a121ea6f79dd89'),
                ('blk7/h0val_81_86.csv', 'd75e1e434d8e9d48d4278befdfdb100a0fc9b80712a3e8d8665022acedc8ceef'),
                ('blk7/h0val_86_91.csv', 'e993869dbaa6ff13cbae3c7cb9b266a000f0a711cce83b75c9e50dc76fcec0bf'),
                ('blk7/h0val_91_96.csv', 'a650765197ff33e86170b6f59a308a5cc521b782ccac76cf5a13ff1956e18b7b'),
                ('blk7/h0val_96_101.csv', '255eceeeccdac76a117f7fa5a78f3ca85acd1026de9b2e64acdf6a6118869c50'),
                ('blk7/stable_0_1.csv', '785e380a8f612b323d20e5971e6bdaee8bf69d53ae89444748b21f31a0d58320'),
                ('blk7/stable_101_106.csv', 'e5b6301b66153cd0a14bd9c4be83ddf25a70a1b09a0d90e6cd51419ea1a3bd9d'),
                ('blk7/stable_106_111.csv', 'b6a22f463d782cefe0cfd4f2ffb5d0c02cef894eaedcbd1340375a9df7a80005'),
                ('blk7/stable_111_116.csv', 'f0ba48fafbf5a0e2af5e834a4bb53b5a160e1db3207707803a747fb894ef914f'),
                ('blk7/stable_116_121.csv', '7e09d796d69fe01419e85f3846af515d53e468b67e2a615c8987f00c475731a9'),
                ('blk7/stable_11_16.csv', 'ac8f7f7d0dda5635f0472a69ee81201176d314991c44c2006e37dc9cb26637af'),
                ('blk7/stable_121_126.csv', 'f85eda738257cdc607c0eebc2b6a55d503de8aaedd54082d96d4c245664797f3'),
                ('blk7/stable_126_131.csv', 'bad6aa3e9f899fd4a80df7b645eb63d6556498b72baece0bac99e0c9b18503f1'),
                ('blk7/stable_131_136.csv', 'cc4cf7a3ac8f2020cef0c194f5b2a159db22b78f934285105864863539be60c1'),
                ('blk7/stable_136_141.csv', '0b469c0ef8b5a65c5a57c27cb8153ee4360a8366868cfc17988e4bad613446c2'),
                ('blk7/stable_141_146.csv', '0c9e2d8d9ed9aa3b495d9980b5050d5efdbc050c402a0cbf0e7d0e417370a147'),
                ('blk7/stable_146_151.csv', '0b772eaf5d8d305595ca9ec9879146f3b03625375bdc31310a2587d0f3571a0e'),
                ('blk7/stable_151_156.csv', 'db2b37d09c08a38067650db55a896eda0d7fdb5c31246ec300cd86eac940aef8'),
                ('blk7/stable_156_161.csv', '628233bd361100c76b973ccfe5fb1f2fffb7cd94ad2cb7e8550796368d61e15b'),
                ('blk7/stable_161_166.csv', '982f2e3ff634dc0e0791e3f1e5847e91e85c4d31cf4169fbad7b8348f565146c'),
                ('blk7/stable_166_171.csv', '9d42a90f104172a942cd56c3b424a3d0602438639acdb5dd91f5ca116eef3965'),
                ('blk7/stable_16_21.csv', '34e291cd422136d85870a33e2cf9c7fc5eff30516f884ff25a970f539920ae33'),
                ('blk7/stable_171_176.csv', '6a0fac879e5f8eb53cf92d46e8e193d2e2b85b3f530b2d5608531fa6683b34bf'),
                ('blk7/stable_176_181.csv', 'a14066a0fd477ab0a4d7d7acbebbc8759fc1c7c14e5bf041fdf5c84e4206ea97'),
                ('blk7/stable_181_186.csv', 'f9919a55c5dd402550da138b7b2b11b1f540f0b9101be5d9cd23cc2ac7470783'),
                ('blk7/stable_186_191.csv', 'fb13a3f3c35cf8b843224af633e1fb45938714bd5aef5e2a8a86b84f15137bae'),
                ('blk7/stable_191_196.csv', 'cb7f1d418356e9d327cf074181a97708941eb3579976317d97b186a26e9ef4a3'),
                ('blk7/stable_196_200.csv', '890af01e2a53efb97797eebebca5a01a63bc673cbbff37f32119ec03278ce9ce'),
                ('blk7/stable_1_6.csv', '08158a5c63b7580c63c6f107d1d27d1fa9b47ae284d316f84e9fe606980c169e'),
                ('blk7/stable_21_26.csv', '72e588cf773f6546e87dae394b0474da8276fefb192e26bc2180e7f61036fc48'),
                ('blk7/stable_26_31.csv', 'be40cb9bb1a7ee8f633a05d75c991ea606bbcfa27cb96307b0953920fee5f6d8'),
                ('blk7/stable_31_36.csv', '035a3b91a90e917c1f9cdc082978b24d0f87f291226db24f4d371166194eaa96'),
                ('blk7/stable_36_41.csv', '19ce034df2241263de34f3591a6b39800a8ed5c77215979053715266820927af'),
                ('blk7/stable_41_46.csv', '707ac7ec3ac9a74df5c8e98219fec947295058959277582ac226681604110684'),
                ('blk7/stable_46_51.csv', 'c7708b52d71778442528bb6afae85ff0518dabbb5bcce60819b5b291d7d1e98d'),
                ('blk7/stable_51_56.csv', 'd1cc7fbac6ed2c69f4490523c76c428b300382dbe5616e6442bced2ee6ce143f'),
                ('blk7/stable_56_61.csv', '12238ea9aca557266ae5d16e7c5d74f1131f28dcdf85318c1d79a63ac4176d2f'),
                ('blk7/stable_61_66.csv', 'f526121db2445a9d0d1b5fd2f14a5738b348697fb33398404d3483dbd9271779'),
                ('blk7/stable_66_71.csv', 'bed6f062e050e84bf576242c894d404bb728ff6af486eda9c58469e39c40dc2b'),
                ('blk7/stable_6_11.csv', '97ca33afbdefe19bfcac0a3a9848dc881519bdf620b75d5a4d5410ee24260d2b'),
                ('blk7/stable_71_76.csv', 'd63ad3c3a63133402b4de84185177ac153e0c4181cf83a1e82003771934749e4'),
                ('blk7/stable_76_81.csv', 'c3c976dfb920086a9513bc893dbdfcb82fa2e67301363a831f587d6da33da317'),
                ('blk7/stable_81_86.csv', '2cd41378892bc8fbd0781bfe81dee285cf11d915515753d445ccf1bbd0be86d0'),
                ('blk7/stable_86_91.csv', '009c9846b219a1d0ee0b995c319a350f32cf402b315080b0f33df5e2faadee65'),
                ('blk7/stable_91_96.csv', 'ef88513f29810d0c1a81290841cd108daadac06b0b63c8dd70aafccfda48b6af'),
                ('blk7/stable_96_101.csv', '855a1fcf7f327cf0bebfce97908f34769aa1a3bc094c5fd60a514ae69ea5d88d')],
 'probe3': [('h0cal',
             None,
             0,
             '0,ad4_v2p_c1full_h0cal_0,0.000000,0.500000,-0.000261,0.003775,92,8,0.680000,0.000000,0.000000,0.000000,-0.000511,0.003648,0.000000,0.000000,0.000000,nan,nan,0.569576,1.000000,0.002597,0.002661,0.965209,1.000000,-0.000267,-0.000635,0.000101,-0.000866,-0.000798,0.000101,0.000000,0.000000,0.000000,0.000000,0.000000,0.420000,8,8,1,0'),
            ('flip',
             0,
             0,
             '0,ad4_v2p_c1full_flip_c0_0,0.003357,0.290000,-0.000073,0.010890,98,0,0.090000,0.003836,-0.010236,0.015846,0.000930,0.012963,0.003836,-0.010236,0.015846,0.141128,0.545473,0.230688,0.478880,0.007056,0.007084,0.667816,1.000000,-0.000244,-0.001164,0.001129,0.001111,0.000541,0.001129,0.006557,0.006163,-0.010747,0.017418,-0.002520,0.290000,0,2,0,0,0.370000'),
            ('stable',
             None,
             0,
             '0,ad4_v2p_c1full_stable_0,-0.005876,0.950000,-0.000481,0.004545,90,0,0.940000,0.000000,-0.007845,-0.009596,-0.000106,0.004988,0.000000,-0.007845,-0.009596,0.437741,1.000000,0.504270,1.000000,0.002932,0.002740,0.939947,1.000000,0.000443,-0.000629,-0.001218,0.000048,0.000907,-0.001218,0.000000,0.000000,0.000000,-0.009025,-0.020408,0.950000,9,9,0,0,0.980000')]}   # สร้างโดย ad4_freeze.py --apply
VARIANTS = ("c1full", "c1restr", "blk7")                 # §7(1) · ลำดับ = ลำดับ contingency N5
VARIANT_SPEC = {"c1full": ("shift", None, "s ∈ {0..m−1} uniform (full group)"),
                "c1restr": ("shift", (40, -40), "s ∈ [40, m−40] inclusive uniform (C1-restricted)"),
                "blk7": ("block", 7, "block-permutation b=7 บน prefix positions (v5 comparator)")}
WORLDS = ("h0cal", "h0val", "h0stress", "stable", "flip", "h0pilot")
SCHEMA_BASE = ("k,tag,obs,p,null_mean,null_q95,n_distinct,n_ties,p_Q4only,S1_Q2,S1_Q3,S1_Q4,nm_eo,q95_eo,S1_Q2_eo,S1_Q3_eo,S1_Q4_eo,"
               "infl_max_obs,infl_top5_obs,infl_max_null_mean,infl_max_null_q95,null_sd,sd_eo,infl_top5_null_mean,infl_top5_null_q95,"
               "nm_Q2,nm_Q3,nm_Q4,nm_Q2_eo,nm_Q3_eo,nm_Q4_eo,S1_f2016,S1_f2017,S1_f2018,S1_f2019,S1_f2020,"
               "p_gt,n_zero,atom_max,obs_zero,rg12_collapse")                 # v6 C′: +5 (41 base) · p_gt/atom = NON-OP · rg12_collapse = N5 eligibility input
RG12_NORAISE_WORLDS = ("h0cal", "h0val", "h0stress", "h0pilot", "main")   # §0 N5 v6: collapse → flag (H0 = variant ineligible · main = ESTIMATION 0-support E-12(b)) · stable/flip/อื่น → FAIL-loud
SCHEMA_EXTRA = {"flip": ",p_eo", "stable": ",p_eo", "h0stress": ",sigma_logsd,sigma_max_over_med,ramp_share"}
CLOSURE_FILES = ("ad4_card.py", "ad1_card.py", "ad2_card.py", "tp1_card.py", "direction_predictor.py", "direction_at_real_exit.py")
L_YEAR = (1.0, 1.15, 1.3, 1.45, 1.6)                       # §7(5) cross-fold level offset 2016..2020
RG15_BASELINE_SHA = "3763a8488c6132882ed317b576be10d30b642ab92a7ddce8698647e6bee0b918"   # sha256(int64 dp) fold 2016 · synth_stable_world(_rng("ad4_rg15")) · default path ก่อนแก้ tp1_card (2026-09-09)


# ============================ identity helpers ============================
def _sha_lf(path):
    return hashlib.sha256(io.open(path, "rb").read().replace(b"\r\n", b"\n")).hexdigest()


def closure_sha():
    h = hashlib.sha256()
    for fn in CLOSURE_FILES:
        h.update(io.open(os.path.join(HERE, fn), "rb").read().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def card_sha_runtime():
    return _sha_lf(CARD_PATH)


def git_state():
    try:
        head = subprocess.run(["git", "-C", HERE, "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
        dirty = bool(subprocess.run(["git", "-C", HERE, "status", "--porcelain", "--", "Scripts", "Plan"], capture_output=True, text=True, check=True).stdout.strip())
        return head, int(dirty)
    except Exception:
        return "n/a", -1


def ks_units_int(p):
    """N2 integer-lattice: p บน grid j/100 → C_k = #{p ≤ k/100} · units = max_k (C_k·100 − k·N) ∈ ℤ · ห้าม float"""
    pj = np.rint(np.asarray(p, float) * 100).astype(np.int64)
    assert np.all(np.abs(np.asarray(p) * 100 - pj) < 1e-6), "p ไม่อยู่บน grid 1/100"
    N = len(pj); k = np.arange(1, 101)
    C = (pj[:, None] <= k[None, :]).sum(0)
    return int((C * 100 - k * N).max())


# ============================ world generators ============================
def _prefix_mask(ad):
    """แถว prefix (te_idx[:3q]) ของทุก fold · union"""
    m = np.zeros(ad.n, bool)
    for (Y, tr, te) in ad.folds:
        te_idx = np.where(te)[0]; q = len(te_idx) // 4
        m[te_idx[:3 * q]] = True
    return m


def _mk_world(ad, y, rng):
    w = AD4.__new__(AD4)
    w.__dict__.update(ad.__dict__)
    w.rl, w.rs = y / 2.0, -y / 2.0
    w.pL, w.pS = y / 2.0, -y / 2.0
    w.d, w.wt = y, np.abs(y)
    w.dd = np.where(rng.random(ad.n) < 0.5, 1, -1)
    return w


def synth_h0_world(ad, rng, rho=0.10, nsig=4, q4_relation=True, sigma=None):
    """H0-C (§3.5-v4): ปี < 2016 relation ρ (= STABLE) · test years: prefix rows labels = noise (ρ=0) · Q4 (ไม่อยู่ใน prefix) คง relation ρ
    sigma: array ต่อแถว (h0stress) คูณเฉพาะ noise term (§7(5)) · None = 1"""
    perm = rng.permutation(ad.NF); fa = perm[:nsig]
    u = np.zeros(ad.NF); u[fa] = 1.0
    pref = _prefix_mask(ad)
    tyears = {f[0] for f in ad.folds}; test_mask = np.array([y_ in tyears for y_ in ad.yr])
    y = np.zeros(ad.n)
    for Y in sorted(set(ad.yr)):
        m = ad.yr == Y
        Z = (ad.X[m] - ad.X[m].mean(0)) / (ad.X[m].std(0) + 1e-12)
        yv = Z @ (rho * u)
        kill = pref[m] if q4_relation else test_mask[m]          # q4_relation=True: prefix rows = noise · False: ทุกแถว test-year = noise (F10)
        yv = np.where(kill, 0.0, yv)
        sig2 = max(1.0 - float(np.var(Z @ (rho * u))), 0.05)      # noise scale แบบ synth_stable (จาก relation เต็ม)
        eps = rng.standard_normal(int(m.sum())) * np.sqrt(sig2)
        if sigma is not None:
            eps = eps * sigma[m]
        y[m] = yv + eps
    return _mk_world(ad, y, rng)


def stress_sigma(ad, rng, phi=0.97, df=5, ramp=2.0):
    """σ_i บนลำดับแถว test-year 2016→2020 ต่อกัน (§7(5) pin): log σ_i = a_i + ln L_year + ln r_k
    a_i = φ·a_{i−1} + √(1−φ²)·η_i · η ~ t(df)/√(df/(df−2)) · a_0 ~ N(0,1) · r_k = 1+(ramp−1)k/(n_te−1) reset ต่อปี · แถว base = 1
    คืน (sigma_full_n, sigma_logsd, sigma_max_over_med, ramp_share)"""
    years = sorted({int(f[0]) for f in ad.folds})
    idx = np.concatenate([np.where(ad.yr == str(Y))[0] if ad.yr.dtype.kind in "SU" else np.where(ad.yr == Y)[0] for Y in years])
    n = len(idx)
    a = np.empty(n); a[0] = rng.standard_normal()
    eta = rng.standard_t(df, size=n) / np.sqrt(df / (df - 2))
    c = np.sqrt(1 - phi ** 2)
    for i in range(1, n):
        a[i] = phi * a[i - 1] + c * eta[i]
    logr, logL, contrast = [], [], []
    for j, Y in enumerate(years):
        m = int((ad.yr == (str(Y) if ad.yr.dtype.kind in "SU" else Y)).sum())
        k = np.arange(m); logr.append(np.log(1 + (ramp - 1) * k / (m - 1)))
        logL.append(np.full(m, np.log(L_YEAR[j])))
        q = m // 4; contrast.append(1 + (ramp - 1) * (3 * q - 1) / (m - 1))
    ls = a + np.concatenate(logL) + np.concatenate(logr)
    sig = np.ones(ad.n); sig[idx] = np.exp(ls)
    sd = float(ls.std(ddof=1))
    return sig, sd, float(np.exp(ls).max() / np.median(np.exp(ls))), float(np.mean(np.log(contrast)) / sd)


def synth_h0_stress_world(ad, rng, phi=0.97, df=5, ramp=2.0, rho=0.10, nsig=4):
    sig, sd, ratio, share = stress_sigma(ad, rng, phi, df, ramp)
    w = synth_h0_world(ad, rng, rho=rho, nsig=nsig, q4_relation=True, sigma=sig)
    w.sigma_stats = (sd, ratio, share)
    return w


def intra_flip_world(ad, rng, pos_q=1, rho=0.10, nsig=4):
    """INTRA-YEAR-FLIP (v1 เดิม · H1 cells · POWER_CELLS ไม่แตะ)"""
    perm = rng.permutation(ad.NF); fa = perm[:nsig]
    u = np.zeros(ad.NF); u[fa] = 1.0
    y = np.zeros(ad.n)
    for Y in sorted(set(ad.yr)):
        m = ad.yr == Y
        idx = np.where(m)[0]
        Z = (ad.X[m] - ad.X[m].mean(0)) / (ad.X[m].std(0) + 1e-12)
        sgn = np.ones(len(idx))
        if int(Y) >= 2016:
            qy = len(idx) // 4
            sgn[pos_q * qy:] = -1.0
        yv = (Z @ (rho * u)) * sgn
        sig2 = max(1.0 - float(np.var(Z @ (rho * u))), 0.05)
        y[m] = yv + rng.standard_normal(len(idx)) * np.sqrt(sig2)
    return _mk_world(ad, y, rng)


# ============================ annual arm (Alt-2 · refit ทุก fold ต่อ draw) ============================
def refit_annual(w, i, rl_arr, rs_arr):
    """annual arm ของ fold i refit บน base tr (ปี < Y) ด้วย labels ที่ส่งเข้า (rotated แล้ว) → (dpA, w_vec)
    fold 2016 refit ≡ cache (base ไม่มีแถวหมุน) · RG13 = regression ของ identity นี้ · ไม่มี dispatch"""
    Y, tr, te = w.folds[i]
    assert w.keep_all.sum() > 0, "keep=zeros ที่ call-site ad4 (RG3)"
    return fit_predict(w.X, w.keep_all, tr, te, rl_arr[tr], rs_arr[tr], w.dd, return_w=True)


def _nanstat(a, kind):
    """influence summary ข้าม draw ที่ share นิยามได้ (la ≢ 0) · ไม่มีเลย = nan (v6 C′ · atom ที่ 0)"""
    a = np.asarray(a, float); a = a[~np.isnan(a)]
    if len(a) == 0: return float("nan")
    return float(a.mean()) if kind == "mean" else float(np.quantile(a, .95, method="linear"))


class RG12Collapse(RuntimeError):
    """RG12 v6: null ยุบ (rg12_code > 0: ทุก draw == obs หรือ null ค่าเดียว) ใน world ที่ไม่อยู่ใน RG12_NORAISE_WORLDS"""


class AD4(AD2):
    # ---------- segments ----------
    def fold_seg(self, te):
        """คืน (te_idx, q, prefix_idx) — quartile = n//4 · remainder→Q4 [R4-D]"""
        te_idx = np.where(te)[0]
        q = len(te_idx) // 4
        return te_idx, q, te_idx[:3 * q]

    # ---------- caches (§7(2b) · override ใน ad4 เท่านั้น · gbm ไม่มี) ----------
    def build_exp_caches(self, gbm=False):
        """PAY_EXP_LIN (v1) + DIR_EXP_LIN[i]=dpA + W_EXP_LIN[i]=w_vec (obs s=0 + RG13 เท่านั้น) · ไม่มี GBM"""
        self.PAY_EXP_LIN, self.DIR_EXP_LIN, self.W_EXP_LIN = {}, {}, {}
        for i, (Y, tr, te) in enumerate(self.folds):
            assert self.keep_all.sum() > 0, "keep=zeros ที่ call-site ad4 (RG3)"
            dpA, wv = fit_predict(self.X, self.keep_all, tr, te, self.rl[tr], self.rs[tr], self.dd, return_w=True)
            self.DIR_EXP_LIN[i] = dpA; self.W_EXP_LIN[i] = wv
            self.PAY_EXP_LIN[i] = np.where(dpA == 1, self.pL[te], self.pS[te])

    # ---------- null: label perms ----------
    def label_perms(self, rng, variant="c1full"):
        """คืน perms ต่อ fold (list ตาม self.folds): shift variant → int s · block variant → order array (bijection บน prefix)
        legacy40 = v1 block-permutation b=40 (RG7 oracle เท่านั้น · rng stream = rng.permutation(nblk) ต่อ fold ตามลำดับ folds)"""
        out = []
        for (Y, tr, te) in self.folds:
            te_idx, q, prefix_idx = self.fold_seg(te)
            m = len(prefix_idx)
            if variant == "legacy40":
                nblk = m // B_LABEL + (1 if m % B_LABEL else 0)
                blocks = [np.arange(k * B_LABEL, min((k + 1) * B_LABEL, m)) for k in range(nblk)]
                out.append(np.concatenate([blocks[j] for j in rng.permutation(nblk)]))
                continue
            kind, par, _ = VARIANT_SPEC[variant]
            if kind == "shift":
                lo, hi = (0, m - 1) if par is None else (par[0], m + par[1])   # inclusive
                assert 0 <= lo <= hi <= m - 1, f"variant {variant}: [{lo},{hi}] ไม่ถูกต้อง m={m}"
                out.append(int(rng.integers(lo, hi + 1)))
            else:
                b = par
                nblk = m // b + (1 if m % b else 0)
                blocks = [np.arange(k * b, min((k + 1) * b, m)) for k in range(nblk)]
                out.append(np.concatenate([blocks[j] for j in rng.permutation(nblk)]))
        return out

    @staticmethod
    def perm_order(perm, m):
        """int s → circular shift order (j → (j+s) mod m) · array → ใช้ตรง (bijection)"""
        if isinstance(perm, (int, np.integer)):
            return (np.arange(m) + int(perm)) % m
        return np.asarray(perm)

    def apply_perms(self, w, perms):
        """Alt-G: apply s-vector บน copy global ของ (rl,rs,pL,pS) ครั้งเดียว · prefix ต่าง fold disjoint ตามปี"""
        rl, rs, pL, pS = w.rl.copy(), w.rs.copy(), w.pL.copy(), w.pS.copy()
        for i, (Y, tr, te) in enumerate(w.folds):
            te_idx, q, prefix_idx = self.fold_seg(te)
            order = self.perm_order(perms[i], len(prefix_idx))
            src = prefix_idx[order]
            rl[prefix_idx] = w.rl[src]; rs[prefix_idx] = w.rs[src]
            pL[prefix_idx] = w.pL[src]; pS[prefix_idx] = w.pS[src]
        return rl, rs, pL, pS

    # ---------- statistic ----------
    def s1_quart(self, w, perms=None, segs=(1, 2, 3), rotate_payoff=True, annual_fn=refit_annual, detail=False, folds=None):
        """S1 = mean over Q2-Q4 rows ของ (pay_quarterly − pay_annual) · pin: float(np.concatenate(la).mean()) · ลำดับ (fold, s ascending)
        rotate_payoff=True (production · N1): ทั้งสอง arm ประเมินด้วย payoff ที่หมุน · annual arm = annual_fn (refit ทุก fold ต่อ draw)
        rotate_payoff=False = legacy v1 path (RG7 oracle เท่านั้น): payoff ไม่หมุน · annual arm = PAY_EXP_LIN cache
        detail=True → dict(la, la_eo, seg, fold, dpA) · folds=None = ทุก fold (default · bit-identical) · folds=(i,) = เฉพาะ fold i (v6 · RG14 local arm)"""
        if perms is not None and rotate_payoff:
            rl_arr, rs_arr, pL_arr, pS_arr = self.apply_perms(w, perms)
        else:
            rl_arr, rs_arr, pL_arr, pS_arr = w.rl, w.rs, w.pL, w.pS
        la, la_eo, seg_id, fold_id, dpA_all, trm_l, sl_l, seg_l = [], [], [], [], {}, [], [], []
        for i, (Y, tr, te) in enumerate(w.folds):
            if folds is not None and i not in folds:
                continue
            te_idx, q, prefix_idx = self.fold_seg(te)
            pos = {v: k for k, v in enumerate(te_idx)}
            if perms is not None and not rotate_payoff:
                # legacy v1 (:50-54): copy สดต่อ fold · หมุน (rl,rs) เฉพาะ prefix ของ fold นี้ (local action) · payoff ไม่หมุน · annual = cache
                order = self.perm_order(perms[i], len(prefix_idx))
                rl_arr = w.rl.copy(); rs_arr = w.rs.copy()
                rl_arr[prefix_idx] = w.rl[prefix_idx[order]]; rs_arr[prefix_idx] = w.rs[prefix_idx[order]]
            if rotate_payoff:
                dpA, wv = annual_fn(w, i, rl_arr, rs_arr)
                dpA_all[i] = (dpA, wv)
            for s in segs:
                seg = te_idx[s * q:(s + 1) * q] if s < 3 else te_idx[3 * q:]
                cutoff = w.dayix[seg[0]] - w.Nemb
                trm = w.dayix < cutoff                              # expanding + prefix · embargo dayix [FB-3]
                segm = np.zeros(w.n, bool); segm[seg] = True
                assert w.keep_all.sum() > 0, "keep=zeros ที่ call-site ad4 (RG3)"
                dp = fit_predict(w.X, w.keep_all, trm, segm, rl_arr[trm], rs_arr[trm], w.dd)
                sl = [pos[r] for r in seg]
                if rotate_payoff:
                    payQ = np.where(dp == 1, pL_arr[segm], pS_arr[segm])
                    payA = np.where(dpA[sl] == 1, pL_arr[seg], pS_arr[seg])
                    payQ_eo = np.where(dp == 1, w.pL[segm], w.pS[segm])
                    payA_eo = np.where(dpA[sl] == 1, w.pL[seg], w.pS[seg])
                    la_eo.append(payQ_eo - payA_eo)
                else:
                    payQ = np.where(dp == 1, w.pL[segm], w.pS[segm])
                    payA = w.PAY_EXP_LIN[i][sl]
                la.append(payQ - payA)
                seg_id.append(s); fold_id.append(i); trm_l.append(trm); sl_l.append(sl); seg_l.append(seg)
        if detail:
            return {"la": la, "la_eo": la_eo, "seg": seg_id, "fold": fold_id, "dpA": dpA_all, "S1": float(np.concatenate(la).mean()),
                    "trm": trm_l, "sl": sl_l, "segrows": seg_l}
        return float(np.concatenate(la).mean())

    # ---------- p-value (§7(4)) ----------
    @staticmethod
    def rg12_code(null, obs, la_obs_zero):
        """RG12 v6 (C′ · §0 N7) รหัส collapse — exact equality (ไม่ใช้ float sd: ค่าคงที่ที่ B=99 ได้ sd ~1e-17 ≠ 0 [F1 Engineer 09-24])
        0 = ไม่ collapse · 1 = ทุก draw == obs ∧ la_obs ≡ 0 (Q≡A ทุกแถว) · 2 = ทุก draw == obs ∧ la_obs ≢ 0 · 3 = null ค่าเดียว ≠ obs
        · ties/atoms ธรรมชาติ (atom ที่ 0 เมื่อ dp≡dpA · Q4 ไม่หมุน) ≠ collapse — p_ge นับ ties เป็น exceedance (conservative)
        · NaN: ไม่อยู่ใน scope (input จริง finite ทั้งหมด วัด 09-24 · residual C)"""
        null = np.asarray(null, float)
        if np.all(null == obs):
            return 1 if la_obs_zero else 2
        if len(np.unique(null)) == 1:
            return 3
        return 0

    def p_one(self, w, tag, B0=B0_CAL, variant="c1full", world=None):
        """คืน dict ตาม schema (41 base + p_eo [flip/stable] + σ 3 [h0stress]) · RG12 รหัส collapse ใน p_one: world ∈ RG12_NORAISE_WORLDS → flag (คอลัมน์ rg12_collapse = รหัส 0-3) · อื่น → raise RG12Collapse"""
        rng = _rng(tag, PERM_ROOT)
        assert w.folds is self.folds, "RG8 folds identity"
        d0 = self.s1_quart(w, None, detail=True)
        obs = d0["S1"]
        nulls, nulls_eo, nseg, nseg_eo, nq4, imax, itop = [], [], [], [], [], [], []
        xh = hashlib.sha256(w.X.tobytes()).hexdigest()
        for _ in range(B0):
            perms = self.label_perms(rng, variant)
            d = self.s1_quart(w, perms, detail=True)
            nulls.append(d["S1"]); nulls_eo.append(float(np.concatenate(d["la_eo"]).mean()))
            nseg.append(_seg_means(d["la"], d["seg"])); nseg_eo.append(_seg_means(d["la_eo"], d["seg"]))
            nq4.append(nseg[-1][2])
            x = np.abs(np.concatenate(d["la"])); sx = x.sum()                # v6 C′: draw ที่ la ≡ 0 (atom ที่ 0) → share ไม่นิยาม = nan (ไม่ใช่ 0/0 warning)
            imax.append(x.max() / sx if sx > 0 else np.nan); itop.append(np.sort(x)[-5:].sum() / sx if sx > 0 else np.nan)
        assert hashlib.sha256(w.X.tobytes()).hexdigest() == xh, "RG3 X-untouched"
        null = np.array(nulls); null_eo = np.array(nulls_eo)
        u_, cnt_ = np.unique(null, return_counts=True)
        n_distinct = len(u_); n_ties = int((null == obs).sum())
        code = self.rg12_code(null, obs, not np.any(np.concatenate(d0["la"])))
        if code and world not in RG12_NORAISE_WORLDS:
            raise RG12Collapse(f"RG12 collapse รหัส {code} (§0 N5 FAIL-loud · world={world}): n_distinct={n_distinct} n_ties={n_ties} (tag {tag})")
        p = (1 + int((null >= obs).sum())) / (B0 + 1)                   # operative (ties = exceedance)
        p_gt = (1 + int((null > obs).sum())) / (B0 + 1)                 # NON-OP: tie-loss / sensitivity bound เท่านั้น
        so = _seg_means(d0["la"], d0["seg"]); so_eo = _seg_means(d0["la_eo"], d0["seg"])
        p_q4 = (1 + int((np.array(nq4) >= so[2]).sum())) / (B0 + 1)
        x0 = np.abs(np.concatenate(d0["la"]))
        fm = _fold_means(d0["la"], d0["fold"], len(w.folds))
        nseg = np.array(nseg); nseg_eo = np.array(nseg_eo)
        out = {"obs": obs, "p": p, "null_mean": float(null.mean()), "null_q95": float(np.quantile(null, .95, method="linear")),
               "n_distinct": n_distinct, "n_ties": n_ties, "p_Q4only": p_q4,
               "p_gt": p_gt, "n_zero": int((null == 0.0).sum()), "atom_max": int(cnt_.max()), "obs_zero": int(obs == 0.0), "rg12_collapse": int(code),
               "S1_Q2": so[0], "S1_Q3": so[1], "S1_Q4": so[2],
               "nm_eo": float(null_eo.mean()), "q95_eo": float(np.quantile(null_eo, .95, method="linear")),
               "S1_Q2_eo": so_eo[0], "S1_Q3_eo": so_eo[1], "S1_Q4_eo": so_eo[2],
               "infl_max_obs": float(x0.max() / x0.sum()) if x0.sum() > 0 else float("nan"), "infl_top5_obs": float(np.sort(x0)[-5:].sum() / x0.sum()) if x0.sum() > 0 else float("nan"),
               "infl_max_null_mean": _nanstat(imax, "mean"), "infl_max_null_q95": _nanstat(imax, "q95"),
               "null_sd": float(null.std(ddof=1)), "sd_eo": float(null_eo.std(ddof=1)),
               "infl_top5_null_mean": _nanstat(itop, "mean"), "infl_top5_null_q95": _nanstat(itop, "q95"),
               "nm_Q2": float(nseg[:, 0].mean()), "nm_Q3": float(nseg[:, 1].mean()), "nm_Q4": float(nseg[:, 2].mean()),
               "nm_Q2_eo": float(nseg_eo[:, 0].mean()), "nm_Q3_eo": float(nseg_eo[:, 1].mean()), "nm_Q4_eo": float(nseg_eo[:, 2].mean())}
        for j, (Y, tr, te) in enumerate(w.folds):
            out[f"S1_f{Y}"] = fm[j]
        if world in ("flip", "stable"):
            out["p_eo"] = (1 + int((null_eo >= obs).sum())) / (B0 + 1)     # obs_eo ≡ obs (N8)
        if world == "h0stress":
            out["sigma_logsd"], out["sigma_max_over_med"], out["ramp_share"] = w.sigma_stats
        return out

    def p_one_legacy(self, w, tag, B0=B0_CAL):
        """v1 path เป๊ะ (RG7 oracle · in-memory · rng stream = v1): obs · null จาก label_perms(rng,'legacy40') · rotate_payoff=False"""
        rng = _rng(tag, PERM_ROOT)
        obs = self.s1_quart(w, None, rotate_payoff=False)
        null = np.array([self.s1_quart(w, self.label_perms(rng, "legacy40"), rotate_payoff=False) for _ in range(B0)])
        p = (1 + int((null >= obs).sum())) / (len(null) + 1)
        return obs, p, float(null.mean()), float(np.quantile(null, 0.95))


def _seg_means(la, seg):
    """pooled row-level mean ต่อ segment (จากชิ้นเดิม · ห้าม mean-of-means)"""
    out = []
    for s in (1, 2, 3):
        parts = [a for a, sg in zip(la, seg) if sg == s]
        out.append(float(np.concatenate(parts).mean()) if parts else float("nan"))
    return out


def _fold_means(la, fold, nf):
    out = []
    for i in range(nf):
        parts = [a for a, f in zip(la, fold) if f == i]
        out.append(float(np.concatenate(parts).mean()) if parts else float("nan"))
    return out


def as_ad4(world):
    w = AD4.__new__(AD4)
    w.__dict__.update(world.__dict__)
    return w


# ============================ tags (RG9) ============================
def world_tag(world, cell, k):
    return f"ad4_v2_{world}_c{cell}_{k}" if cell is not None else f"ad4_v2_{world}_{k}"


def null_tag(variant, world, cell, k):
    return f"ad4_v2p_{variant}_{world}_c{cell}_{k}" if cell is not None else f"ad4_v2p_{variant}_{world}_{k}"


def tag_universe():
    """ทุก tag ของ certify v2 + pilot + oracle namespace (v1) + RG14 · ทุก mode"""
    tags = []
    for world in ("h0cal", "h0val", "h0stress", "stable"):
        for k in range(CERT_N):
            tags.append(world_tag(world, None, k))
            for v in VARIANTS:
                tags.append(null_tag(v, world, None, k))
    for ci in range(len(POWER_CELLS)):
        for k in range(CERT_N_POWER):
            tags.append(world_tag("flip", ci, k))
            for v in VARIANTS:
                tags.append(null_tag(v, "flip", ci, k))
    for k in range(30):
        tags.append(f"ad4_v2_h0pilot_{k}"); tags.append(null_tag("c1full", "h0pilot", None, k))
    for k in range(CERT_N):
        tags.append(f"ad4_cert_s_{k}"); tags.append(f"ad4_certp_{k}")
    for ci in range(len(POWER_CELLS)):
        for k in range(CERT_N_POWER):
            tags.append(f"ad4_pw_{ci}_{k}"); tags.append(f"ad4_pwp_{ci}_{k}")
    tags += list(RG14_TAGS) + [f"{t}_p" for t in RG14_TAGS] + ["ad4_reg", "ad4_reg_p", "ad4_reg_pone", "ad4_rg15", "ad4_rg13", "ad4_rg4", "ad4_h0c_reg", "ad4_stress_reg", "engrg12_stable_2", "engrg12_stable_2_p", "ad4_rg12_fix"]
    return tags


def rg9_check(verbose=True):
    tags = tag_universe()
    crcs = {zlib.crc32(t.encode()) & 0xffffffff for t in tags}
    n = len(tags)
    assert len(set(tags)) == n, "tag ซ้ำ"
    assert len(crcs) == n, f"RG9 crc32 collision: {n - len(crcs)}"
    p_birthday = 1 - np.exp(-n * (n - 1) / (2 * 2 ** 32))
    if verbose:
        print(f"[RG9] tag universe n={n} · crc32 unique ✓ · birthday P(collision)={p_birthday*100:.3f}% (emit · ไม่ pin)")
    return n, p_birthday


# ============================ structural AST assert (§7(2b) R-5) ============================
def annual_fn_ast_check(src=None):
    """call-site ของ s1_quart ที่ส่ง annual_fn ≠ refit_annual ต้องมี 1 แห่งเดียว = ใน mode_regress · ห้าม **kwargs/*args · positional ≤ 2 (w, perms)
    · def refit_annual มี 1 แห่งที่ col 0 · ห้ามผูกชื่อ refit_annual นอก def (assign/alias/import) · src=None = ไฟล์นี้ (self-test ส่ง source ที่ mutate)"""
    src = src if src is not None else io.open(os.path.abspath(__file__), encoding="utf-8").read()
    tree = _ast.parse(src)
    sites, kw_sites, rebinds, pos_sites = [], [], [], []
    def enclosing(node, stack):
        # outermost def (nested closure ภายใน mode_regress = ไม่มีตัวตนระดับ module · นับเป็น site ของ mode_regress)
        for f in stack:
            if isinstance(f, (_ast.FunctionDef, _ast.AsyncFunctionDef)): return f.name
        return "<module>"
    stack = []
    def visit(node):
        stack.append(node)
        for ch in _ast.iter_child_nodes(node):
            if isinstance(ch, _ast.Call) and isinstance(ch.func, _ast.Attribute) and ch.func.attr == "s1_quart":
                if any(k.arg is None for k in ch.keywords): kw_sites.append(enclosing(ch, stack))
                if len(ch.args) > 2 or any(isinstance(a_, _ast.Starred) for a_ in ch.args): pos_sites.append(enclosing(ch, stack))
                for k in ch.keywords:
                    if k.arg == "annual_fn" and not (isinstance(k.value, _ast.Name) and k.value.id == "refit_annual"):
                        sites.append(enclosing(ch, stack))
            if isinstance(ch, (_ast.Assign, _ast.AnnAssign, _ast.AugAssign)):
                tg = ch.targets if isinstance(ch, _ast.Assign) else [ch.target]
                if any(isinstance(t, _ast.Name) and t.id == "refit_annual" for t in tg): rebinds.append(enclosing(ch, stack))
            if isinstance(ch, (_ast.Import, _ast.ImportFrom)) and any((a_.asname or a_.name) == "refit_annual" for a_ in ch.names):
                rebinds.append(enclosing(ch, stack))
            visit(ch)
        stack.pop()
    visit(tree)
    defs = [n for n in _ast.walk(tree) if isinstance(n, (_ast.FunctionDef, _ast.AsyncFunctionDef)) and n.name == "refit_annual"]
    assert sites == ["mode_regress"], f"annual_fn ≠ refit_annual call-site ต้องมี 1 แห่ง = mode_regress · พบ {sites}"
    assert not kw_sites, f"s1_quart call-site มี **kwargs: {kw_sites}"
    assert not pos_sites, f"s1_quart call-site positional > 2 หรือ *args: {pos_sites}"
    assert len(defs) == 1 and defs[0].col_offset == 0, f"def refit_annual ต้องมี 1 แห่งที่ module level · พบ {len(defs)}"
    assert not rebinds, f"ชื่อ refit_annual ถูก assign/alias นอก def: {rebinds}"
    return True


def ast_guard_selftest():
    """mutation self-test ของ guard (F3 execution-review): source ที่ mutate 7 ทางต้องทำให้ annual_fn_ast_check raise ทุกทาง"""
    src = io.open(os.path.abspath(__file__), encoding="utf-8").read()
    muts = [
        "\ndef _m(ad, w):\n    return ad.s1_quart(w, None, annual_fn=lambda w_, i, a, b: (w_.DIR_EXP_LIN[i], w_.W_EXP_LIN[i]))\n",
        "\ndef _m(ad, w, kw):\n    return ad.s1_quart(w, None, **kw)\n",
        "\ndef _m(ad, w, a):\n    return ad.s1_quart(w, None, (1, 2, 3), True, a)\n",
        "\ndef _m(ad, w, args):\n    return ad.s1_quart(w, *args)\n",
        "\ndef refit_annual(w, i, a, b):\n    return None\n",
        "\nrefit_annual = None\n",
        "\nfrom ad1_card import AD1 as refit_annual\n",
    ]
    for j, m in enumerate(muts):
        try:
            annual_fn_ast_check(src + m)
        except AssertionError:
            continue
        raise AssertionError(f"AST guard self-test: mutation #{j+1} ไม่ถูกจับ")
    return True


# ============================ chunk protocol (§7(6)) ============================
def header_fields(ad, variant, world, cell):
    head, dirty = git_state()
    return {"variant": variant, "world": world, "cell": "" if cell is None else cell, "PERM_ROOT": PERM_ROOT, "B0": B0_CAL,
            "N": CERT_N_POWER if world == "flip" else (30 if world == "h0pilot" else CERT_N),
            "POWER_CELLS": str(POWER_CELLS).replace(" ", ""), "alpha_cap": ALPHA_NOM,
            "closure_sha": closure_sha(), "SPEC_SHA": SPEC_SHA, "card_sha_runtime": card_sha_runtime(),
            "git_head": head, "dirty": dirty, "n": ad.n, "NF": ad.NF, "Nemb": int(ad.Nemb),
            "fold_sizes": str([int(t.sum()) for (_, _, t) in ad.folds]).replace(" ", ""),
            "prefix_sizes": str([3 * (int(t.sum()) // 4) for (_, _, t) in ad.folds]).replace(" ", ""),   # card :91 "prefix [114,…]" (F9)
            "X_sha": hashlib.sha256(ad.X.tobytes()).hexdigest(), "dayix_sha": hashlib.sha256(ad.dayix.tobytes()).hexdigest(),
            "numpy": np.__version__, "blas": "openblas", "threads": os.environ.get("OPENBLAS_NUM_THREADS", "?"), "field_precision": "6dp"}


def schema_for(world):
    return SCHEMA_BASE + SCHEMA_EXTRA.get(world, "")


def make_world(ad, world, cell, k):
    rng = _rng(world_tag(world, cell, k), PERM_ROOT)
    if world in ("h0cal", "h0val", "h0pilot"):
        return as_ad4(synth_h0_world(ad, rng))
    if world == "h0stress":
        return as_ad4(synth_h0_stress_world(ad, rng))
    if world == "stable":
        return as_ad4(synth_stable_world(ad, rng))
    if world == "flip":
        pos_q, rho = POWER_CELLS[cell]
        return as_ad4(intra_flip_world(ad, rng, pos_q=pos_q, rho=rho))
    raise ValueError(world)


def fmt_field(x):
    """กฎ 6 ทศนิยม (card :91) · ใช้ทั้ง chunk และ probe ของ main"""
    return f"{x:.6f}" if isinstance(x, float) else str(x)


def cert_chunk(ad, variant, world, cell, k0, k1):
    """chunk-file `.tmp` (newline="\\n") → os.replace · header 2 บรรทัด (# identity · # schema) · row-count assert · oracle dir ไม่ถูกเปิดเขียน"""
    assert variant in VARIANTS and world in WORLDS
    assert (world == "flip") == (cell is not None), "cell เฉพาะ world=flip"
    if world == "h0stress": assert variant == "c1full" or os.environ.get("AD4_CONTINGENCY") == variant, "h0stress = PRIMARY (+contingency variant ผ่าน AD4_CONTINGENCY)"
    hf = header_fields(ad, variant, world, cell)
    assert hf["card_sha_runtime"] == SPEC_SHA, f"N11: card_sha_runtime {hf['card_sha_runtime'][:12]} ≠ SPEC_SHA {SPEC_SHA[:12]} — card ถูกแก้หลัง commit spec · หยุด"
    annual_fn_ast_check(); rg9_check(verbose=False); require_receipt()
    d = os.path.join(CERT_DIR_V2, variant); os.makedirs(d, exist_ok=True)
    name = f"{world}_c{cell}_{k0}_{k1}.csv" if cell is not None else f"{world}_{k0}_{k1}.csv"
    path = os.path.join(d, name); tmp = path + ".tmp"
    assert not os.path.exists(path), f"chunk มีอยู่แล้ว {path} (ไม่ append · ไม่ทับ)"
    schema = schema_for(world); cols = schema.split(",")
    rows = []
    t0 = time.time()
    for k in range(k0, k1):
        w = make_world(ad, world, cell, k); w.build_exp_caches()
        r = ad.p_one(w, null_tag(variant, world, cell, k), B0=B0_CAL, variant=variant, world=world)
        vals = [str(k), null_tag(variant, world, cell, k)] + [fmt_field(r[c]) for c in cols[2:]]
        rows.append(",".join(vals))
        if world == "h0pilot":
            print(f"  [{variant}/h0pilot] k={k} · {time.time()-t0:.0f}s (persist เท่านั้น · ไม่พิมพ์ p/obs — RI-5)", flush=True)
        else:
            print(f"  [{variant}/{world}{'' if cell is None else '/c'+str(cell)}] k={k} p={r['p']:.2f} obs={r['obs']:+.4f} · {time.time()-t0:.0f}s", flush=True)
        if r["rg12_collapse"]:
            print(f"  ⚠ RG12 collapse รหัส {r['rg12_collapse']} · {variant}/{world} k={k} · row บันทึกตามจริง" + (" → §0 N5: variant ineligible" if world in ("h0cal", "h0val") else " (NON-OP · นับใน readout)"), flush=True)
    assert len(rows) == k1 - k0, "row-count"
    with io.open(tmp, "w", encoding="utf-8", newline="\n") as f:
        hdr = "# " + json.dumps(hf, ensure_ascii=False)
        assert json.loads(hdr[2:]) == hf, "header round-trip (F1 execution-review)"
        f.write(hdr + "\n")
        f.write("# schema: " + schema + "\n")
        f.write("\n".join(rows) + "\n")
    os.replace(tmp, path)
    print(f"[cert_v2] {variant}/{world} cell={cell} draws {k0}..{k1-1} → {path} · {(time.time()-t0)/max(1,k1-k0):.1f} s/draw")


def read_chunks():
    """อ่านทุก chunk v2 → dict[(variant, world, cell)] = (header dict, schema, rows list of dict)"""
    out = {}
    if not os.path.isdir(CERT_DIR_V2): return out
    for variant in VARIANTS:                                              # เฉพาะ dir ของ variant (CERT_DIR_V2 มี rg14/ + regress_receipt.json ด้วย)
        d = os.path.join(CERT_DIR_V2, variant)
        if not os.path.isdir(d): continue
        for fn in sorted(os.listdir(d)):
            if not fn.endswith(".csv"): continue
            lines = io.open(os.path.join(d, fn), encoding="utf-8").read().split("\n")
            hf = json.loads(lines[0][2:])
            assert lines[1].startswith("# schema: "), fn
            schema = lines[1][len("# schema: "):]; cols = schema.split(",")
            world = hf["world"]; cell = hf["cell"] if hf["cell"] != "" else None
            key = (variant, world, cell)
            rows = [dict(zip(cols, l.split(","))) for l in lines[2:] if l.strip()]
            if key in out:
                h0, s0, r0 = out[key]
                for f_ in hf:
                    assert h0.get(f_) == hf[f_], f"header field {f_} ต่างกันภายใน series {key}: {h0.get(f_)} vs {hf[f_]}"
                assert s0 == schema, f"schema ต่างกันภายใน series {key}"
                out[key] = (h0, s0, r0 + rows)
            else:
                out[key] = (hf, schema, rows)
    for key, (hf, schema, rows) in out.items():
        ks = sorted(int(r["k"]) for r in rows)
        assert ks == list(range(len(ks))), f"continuity {key}: k ไม่ต่อเนื่อง"
        assert len(rows) <= int(hf["N"]), f"{key}: rows {len(rows)} > N {hf['N']}"
        if len(rows) < int(hf["N"]): print(f"  [staging] {key}: {len(rows)}/{hf['N']} draws (ยังไม่ครบ)")
    return out


# ============================ cert_report_v2 (§7(7)) ============================
READOUT_REGISTRY = [
    ("alpha_dec", "chunk-col"), ("eligibility_ks", "chunk-col"), ("branch_R6", "chunk-col"), ("rank_threshold", "definitional"),
    ("FPR_at_alpha_pooled", "chunk-col"), ("FPR_cal", "chunk-col"), ("FPR_val", "chunk-col"), ("rejection_at_redundant", "chunk-col"),
    ("detection_7cells", "chunk-col"), ("detection_vs_achieved_size", "chunk-col"), ("p_Q4only", "chunk-col"), ("FPR_H0_pQ4only", "chunk-col"),
    ("runtime_OC", "chunk-col"), ("max_over_21", "chunk-col"), ("power_bar", "chunk-col"), ("stress_paired", "chunk-col"),
    ("stress_KS", "chunk-col"), ("c2c5_prediction", "chunk-col"), ("comparators", "chunk-col"), ("v1_table", "path-meta"),
    ("per_fold_obs", "chunk-col"), ("per_fold_null", "declared-drop"), ("d_ACF_post_freeze", "post-freeze-real"),
    ("min_p", "definitional"), ("sd_ratio_bootstrap", "chunk-col"), ("p_eo", "chunk-col"), ("sigma_stats", "chunk-col"),
    ("influence", "chunk-col"), ("main_estimate", "main-only"), ("epoch_table", "path-meta"),
    ("tie_loss", "chunk-col"), ("ks_p_gt", "chunk-col"), ("atom_support", "chunk-col")]
SOURCES = {"chunk-col", "path-meta", "definitional", "post-freeze-real", "main-only", "declared-drop"}
REGISTRY_COLS = {"alpha_dec": ["p"], "eligibility_ks": ["p", "rg12_collapse"], "branch_R6": ["p"], "FPR_at_alpha_pooled": ["p"], "FPR_cal": ["p"], "FPR_val": ["p"],
                 "rejection_at_redundant": ["p"], "detection_7cells": ["p"], "detection_vs_achieved_size": ["p"], "p_Q4only": ["p_Q4only"],
                 "FPR_H0_pQ4only": ["p_Q4only"], "runtime_OC": ["p"], "max_over_21": ["p"], "power_bar": ["p"], "stress_paired": ["p"], "stress_KS": ["p"],
                 "c2c5_prediction": ["S1_Q2", "S1_Q3", "S1_Q4"], "comparators": ["p"], "per_fold_obs": ["S1_f2016", "S1_f2017", "S1_f2018", "S1_f2019", "S1_f2020"],
                 "sd_ratio_bootstrap": ["null_sd", "sd_eo"], "p_eo": ["p_eo"], "sigma_stats": ["sigma_logsd", "sigma_max_over_med", "ramp_share"],
                 "influence": ["infl_max_obs", "infl_top5_obs", "infl_max_null_mean", "infl_max_null_q95", "infl_top5_null_mean", "infl_top5_null_q95"],
                 "tie_loss": ["p", "p_gt"], "ks_p_gt": ["p_gt"], "atom_support": ["n_distinct", "n_ties", "n_zero", "atom_max", "obs_zero"]}


def registry_check():
    allcols = set((SCHEMA_BASE + ",p_eo,sigma_logsd,sigma_max_over_med,ramp_share").split(","))
    for name, src in READOUT_REGISTRY:
        assert src in SOURCES, f"registry {name}: source {src} ∉ enum"
        if src == "chunk-col":
            for c in REGISTRY_COLS[name]:
                assert c in allcols, f"registry {name}: column {c} ไม่อยู่ใน schema"
    return True


def _wilson_upper(x, n, z=1.959964):
    p = x / n; d = 1 + z * z / n
    return (p + z * z / (2 * n) + z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / d


def decide_eligibility(pc, pv, cc, cv):
    """§0 N2/N5: (eligible, ks_units, จำนวนแถวที่ยุบ, pooled) จาก p และ rg12_collapse ของ h0cal/h0val · ใช้ทั้ง report และ main"""
    pooled = np.concatenate([pc, pv]); ku = ks_units_int(pooled); ncol = int((np.concatenate([cc, cv]) > 0).sum())
    return bool(ku <= KS_T_UNITS * 100 and ncol == 0), ku, ncol, pooled


def decide_alpha(pooled):
    """§0 N3: (q05, α*_dec, rank threshold ที่ B0)"""
    q05 = float(np.quantile(pooled, 0.05, method="linear")); a_dec = min(q05, ALPHA_NOM)
    return q05, a_dec, int(np.floor(a_dec * (B0_CAL + 1)))


def decide_ranks(p): return np.rint(p * (B0_CAL + 1)).astype(int)


def decide_branch(mx, a_dec): return "FREE-KILL" if mx < a_dec else "ESTIMATION"   # §0 N4 (strict <)


def cert_report_v2():
    registry_check(); annual_fn_ast_check(); rg9_check(verbose=False)
    ch = read_chunks()
    assert ch, "ไม่มี chunk v2"
    # ---- cross-series pooling invariants + epoch table ----
    inv = ("PERM_ROOT", "B0", "N", "POWER_CELLS", "alpha_cap", "SPEC_SHA", "n", "NF", "Nemb", "fold_sizes", "prefix_sizes", "X_sha", "dayix_sha")
    ref = None; epochs = {}
    for key, (hf, schema, rows) in ch.items():
        vals = {f_: hf[f_] for f_ in inv if f_ != "N"}
        if ref is None: ref = vals
        assert vals == ref, f"pooling invariant ต่างกัน {key}: {vals} vs {ref}"
        assert hf["card_sha_runtime"] == SPEC_SHA_CERT and hf["SPEC_SHA"] == SPEC_SHA_CERT, f"N11 card_sha_runtime/SPEC_SHA ≠ SPEC_SHA_CERT ใน series {key}"
        epochs.setdefault(hf["closure_sha"], []).append(key)
    def P(key, col="p"):
        return np.array([float(r[col]) for r in ch[key][2]])
    def have(v, world, cell=None): return (v, world, cell) in ch
    print("=" * 100)
    print("[OPERATIVE block · §7(7) RI-2 · null ของ main ตาม §0 N5 · เกณฑ์ = §0 N2/N3/N4]")
    elig = {}
    for v in VARIANTS:
        if not (have(v, "h0cal") and have(v, "h0val")):
            print(f"  eligibility {v}: ยังไม่มี h0cal+h0val ครบ"); continue
        pc, pv = P((v, "h0cal", None)), P((v, "h0val", None))
        pooled = np.concatenate([pc, pv])
        if len(pooled) < 2 * CERT_N:
            print(f"  eligibility {v}: pooled {len(pooled)}/400 (staging · ยังไม่ตัดสิน)"); continue
        assert not np.array_equal(pc, pv), f"RG12 collision p_cal == p_val ({v})"
        el, ku, ncol, pooled = decide_eligibility(pc, pv, P((v, "h0cal", None), "rg12_collapse"), P((v, "h0val", None), "rg12_collapse"))   # §0 N5 v6 · นับแถว (รหัส 1-3)
        assert isinstance(ku, (int, np.integer)), "RG12 ks_units ต้องเป็น int"
        elig[v] = (el, ku, pooled)
        atoms = {a: float((np.rint(pooled * 100) <= a).mean()) for a in (1, 2, 5)}
        print(f"  eligibility {v}: ks_units={ku} vs KS_T_UNITS·100={KS_T_UNITS*100} · RG12 collapse rows={ncol} → {'eligible' if elig[v][0] else 'INELIGIBLE'}{' (N5: collapse ใน H0)' if ncol else ''} · atoms P(p≤.01/.02/.05)={atoms[1]:.3f}/{atoms[2]:.3f}/{atoms[5]:.3f}")
    main_null = None; pending = False
    for v in VARIANTS:                                   # N5 ตามลำดับ c1full → c1restr → blk7 · variant ก่อนหน้าต้องมีผลครบและ ineligible ก่อนเลื่อน (F11)
        if v not in elig: pending = True; break
        if elig[v][0]: main_null = v; break
    if main_null is None:
        if pending:
            print("  null ของ main: ยังตัดสินไม่ได้ (variant ถัดไปตามลำดับ N5 ยังไม่ครบ h0cal+h0val · A-1 staging)"); return
        print("  N5(0): ทุก variant ineligible ⇒ certify FAIL-loud · ไม่คำนวณ R6 · ไม่ charge · known-result → report วิน")
        raise SystemExit(2)
    pooled = elig[main_null][2]
    q05, a_dec, thr = decide_alpha(pooled)
    srt = np.sort(pooled)
    print(f"  null ของ main = {main_null} (N5: {'PRIMARY eligible' if main_null == 'c1full' else 'contingency ' + main_null})")
    print(f"  α*_dec = min(q05 pooled N=400 = {q05:.4f}, {ALPHA_NOM}) = {a_dec:.4f} · order-stat bracket #12..#29 = [{srt[11]:.3f}, {srt[28]:.3f}] · rank threshold floor(α*·(B0+1)) = {thr}")
    def tie_loss(key):
        """NON-OP (v6 C′): share draw ที่ rank(p_gt) ≤ thr < rank(p_ge) = การตัดสินที่ ties พลิก · + detection ใต้ p_gt (sensitivity bound)"""
        rg = np.rint(P(key) * (B0_CAL + 1)).astype(int); rt = np.rint(P(key, "p_gt") * (B0_CAL + 1)).astype(int)
        return float(((rt <= thr) & (rg > thr)).mean()), float((rt <= thr).mean())
    det, tl = {}, {}
    for ci in range(len(POWER_CELLS)):
        if not have(main_null, "flip", ci): continue
        pf = P((main_null, "flip", ci))
        if len(pf) < CERT_N_POWER: print(f"  [staging] cell {ci}: {len(pf)}/50"); continue
        rank = decide_ranks(pf)
        det[ci] = (float((rank <= thr).mean()), float((pf < a_dec).mean()), float((pf <= a_dec).mean()))
        tl[ci] = tie_loss((main_null, "flip", ci))
    if len(det) == len(POWER_CELLS):
        mx = max(d[0] for d in det.values())
        branch = "FREE-KILL (structural — budget-exempt)" if decide_branch(mx, a_dec) == "FREE-KILL" else "ESTIMATION (+1 ⇒ 7/40 ที่ main)"
        print(f"  R6 (N4 verbatim · rank rule): empirical max detection ทั่ว 7 cells ของ null ของ main = {mx*100:.1f}% {'<' if mx < a_dec else '≥'} α*_dec {a_dec:.4f} → **{branch}** · charge = {'0 (exempt)' if mx < a_dec else '+1 ⇒ 7/40'}")
        if mx < a_dec:
            print(f"  scope-tag FREE-KILL (v6 C′ · ติดคู่ verdict): max tie-loss ข้าม 7 cells = {max(t[0] for t in tl.values())*100:.1f}% · max detection ใต้ p_gt = {max(t[1] for t in tl.values())*100:.1f}% (NON-OP sensitivity bound · ไม่เปลี่ยน branch)")
    else:
        print(f"  R6: H1 cells ครบ {len(det)}/7 — branch ยังตัดสินไม่ได้")
    print("=" * 100)
    NO = "[NON-OPERATIVE readout · ไม่เข้า branch/charge/α*/p/verdict]"
    if tl:
        print(f"{NO} tie-loss ต่อ cell ({main_null} · rank rule thr={thr}): " + " · ".join(f"c{ci} {t[0]*100:.0f}% (det p_gt {t[1]*100:.0f}%)" for ci, t in tl.items()))
    for v in VARIANTS:
        if v not in elig: continue
        pc, pv, pl = P((v, "h0cal", None)), P((v, "h0val", None)), elig[v][2]
        pgt = np.concatenate([P((v, "h0cal", None), "p_gt"), P((v, "h0val", None), "p_gt")])
        tlh = np.mean([tie_loss((v, w_, None))[0] for w_ in ("h0cal", "h0val")])
        ntz = np.concatenate([P((v, w_, None), "n_ties") for w_ in ("h0cal", "h0val")]); amx = np.concatenate([P((v, w_, None), "atom_max") for w_ in ("h0cal", "h0val")])
        print(f"{NO} {v}: ties/atoms (H0 400): share(n_ties>0)={(ntz>0).mean()*100:.1f}% · median atom_max={np.median(amx):.0f} · share(obs==0)={np.concatenate([P((v, w_, None), 'obs_zero') for w_ in ('h0cal','h0val')]).mean()*100:.1f}% · "
              f"tie-loss H0={tlh*100:.1f}% · KS⁺ บน p_gt ks_units={ks_units_int(pgt)} ({'>' if ks_units_int(pgt) > KS_T_UNITS*100 else '≤'} t · sensitivity bound)")
        if have(v, "stable"):
            print(f"{NO} {v}: tie-loss STABLE={tie_loss((v, 'stable', None))[0]*100:.1f}% · share(n_ties>0)={(P((v,'stable',None),'n_ties')>0).mean()*100:.1f}%")
        print(f"{NO} {v}: FPR@α* pooled(<)={(pl < a_dec).mean()*100:.1f}% (≤)={(pl <= a_dec).mean()*100:.1f}% · FPR_cal={(pc <= a_dec).mean()*100:.1f}% · FPR_val={(pv <= a_dec).mean()*100:.1f}% · "
              f"FPR(H0, p_Q4only)={(np.concatenate([P((v,'h0cal',None),'p_Q4only'), P((v,'h0val',None),'p_Q4only')]) <= a_dec).mean()*100:.1f}% · q05={float(np.quantile(pl,.05)):.4f}")
        if have(v, "stable"):
            ps = P((v, "stable", None)); x = int((ps <= a_dec).sum())
            dps = P((v, "stable", None), "p_eo") - ps
            print(f"{NO} {v}: rejection@redundant (<)={(ps < a_dec).mean()*100:.1f}% (≤)={x/len(ps)*100:.1f}% Wilson-upper={_wilson_upper(x, len(ps))*100:.1f}% · p_eo median={np.median(P((v,'stable',None),'p_eo')):.2f} · paired Δp mean={dps.mean():+.4f} share(Δp<0)={(dps<0).mean()*100:.1f}%")
        # influence-concentration · sd-ratio paired-bootstrap · per-fold obs (N8 · §7.1 decision 2 · F8 execution-review)
        h0keys = [(v, "h0cal", None), (v, "h0val", None)]
        col = lambda c: np.concatenate([P(k_, c) for k_ in h0keys])
        print(f"{NO} {v}: influence (nanmedian ข้าม 400 H0 worlds · obs==0 → nan {int(np.isnan(col('infl_max_obs')).sum())} worlds): obs max-share={np.nanmedian(col('infl_max_obs')):.3f} top5={np.nanmedian(col('infl_top5_obs')):.3f} · null max-share mean={np.nanmedian(col('infl_max_null_mean')):.3f} q95={np.nanmedian(col('infl_max_null_q95')):.3f}")
        ratio = col("null_sd") / col("sd_eo"); brng = np.random.default_rng(20260909); bs = np.array([ratio[brng.integers(0, len(ratio), len(ratio))].mean() for _ in range(2000)])
        print(f"{NO} {v}: sd-ratio null_sd/sd_eo world-level mean={ratio.mean():.4f} · paired-bootstrap 95% CI [{np.quantile(bs,.025):.4f}, {np.quantile(bs,.975):.4f}] (B=2000 seed 20260909 · descriptive)")
        print(f"{NO} {v}: per-fold obs mean (H0 pooled): " + " · ".join(f"{c}={np.mean(col(c)):+.4f}" for c in ("S1_f2016","S1_f2017","S1_f2018","S1_f2019","S1_f2020")))
        cells = {ci: P((v, "flip", ci)) for ci in range(len(POWER_CELLS)) if have(v, "flip", ci)}
        if cells:
            s = " · ".join(f"c{ci}(Q{POWER_CELLS[ci][0]+1},ρ{POWER_CELLS[ci][1]}) <{(pf<a_dec).mean()*100:.0f}% ≤{(pf<=a_dec).mean()*100:.0f}%" for ci, pf in cells.items())
            print(f"{NO} {v}: detection 7 cells: {s}")
            ach = (pl <= a_dec).mean()
            print(f"{NO} {v}: detection vs achieved size {ach*100:.1f}%: {[round((pf<=a_dec).mean()-ach,3) for pf in cells.values()]}")
            xs = max(int((pf <= a_dec).sum()) for pf in cells.values())
            print(f"{NO} {v}: power-bar (80% @ FPR≤5% · norm AD-3): cell แข็งสุด x={xs}/50 Wilson-upper={_wilson_upper(xs,50):.3f} → {'under-powered เทียบ 80%' if xs <= 34 else 'inconclusive at N=50'}")
            dps = [P((v, "flip", ci), "p_eo") - P((v, "flip", ci), "p") for ci in cells]
            if dps:
                dpa = np.concatenate(dps)
                print(f"{NO} {v}: paired Δp = p_eo − p_rot ต่อ draw (flip 7 cells · N8): mean={dpa.mean():+.4f} · share(Δp<0)={(dpa<0).mean()*100:.1f}% · share(Δp>0)={(dpa>0).mean()*100:.1f}%")
            for ci in (2, 5):
                if ci in cells:
                    sm = [np.mean(P((v, 'flip', ci), c)) for c in ("S1_Q2", "S1_Q3", "S1_Q4")]
                    print(f"{NO} {v}: c{ci} per-segment prediction E[S1_Q2,Q3,Q4]={[round(x,4) for x in sm]} · คาด Q4<0 ∧ Q2,Q3≥0 → {'ตรง' if sm[2] < 0 and sm[0] >= 0 and sm[1] >= 0 else 'ไม่ตรง (flag)'}")
    if all(have(v, "flip", ci) for v in VARIANTS for ci in range(len(POWER_CELLS))):
        m21 = max((P((v, "flip", ci)) <= a_dec).mean() for v in VARIANTS for ci in range(len(POWER_CELLS)))
        print(f"{NO} max-over-21 (≤) = {m21*100:.1f}% (descriptive เท่านั้น · ไม่ใช่ branch)")
    r = float((elig[main_null][2] <= a_dec).mean())
    xmax = int(np.floor(a_dec * CERT_N_POWER - 1e-9))
    from math import comb
    binom_le = lambda rate: sum(comb(CERT_N_POWER, x) * rate ** x * (1 - rate) ** (CERT_N_POWER - x) for x in range(xmax + 1))
    if len(det) == len(POWER_CELLS):
        oc = float(np.prod([binom_le(det[ci][2]) for ci in range(len(POWER_CELLS))]))
        print(f"{NO} run-time OC (N12 · per-cell rate ที่วัดได้ = detection(≤) ต่อ cell {[round(det[ci][2],3) for ci in range(7)]}): P(free-KILL | rates เหล่านี้) = {oc*100:.2f}% (x≤{xmax} ทุก cell) · authoritative = run-time")
    print(f"{NO} OC reference homogeneous @achieved size {r*100:.1f}% (= ปลายล่าง bracket N12 · ไม่ใช่ per-cell): {binom_le(r)**7*100:.2f}%")
    if have(main_null, "h0stress"):
        pst = P((main_null, "h0stress", None)); pl = elig[main_null][2]
        dlt = (pst <= a_dec).mean() - (pl <= a_dec).mean()
        lab = "consistent" if abs(dlt) < 0.03 else ("inconclusive" if abs(dlt) <= 0.037 else "significant")
        ku_s = ks_units_int(pst)
        try:
            from scipy.stats import ks_2samp
            ks2 = ks_2samp(pst, pl).pvalue
        except Exception:
            ks2 = float("nan")
        sig = [np.median(P((main_null, "h0stress", None), c)) for c in ("sigma_logsd", "sigma_max_over_med", "ramp_share")]
        print(f"{NO} stress paired: FPR_stress − FPR@α*(pooled 400) = {dlt*100:+.2f}pp → {lab} (±3.70pp) · KS⁺ p_stress ks_units={ku_s} ({'>' if ku_s > KS_T_UNITS*100 else '≤'} t) · two-sample KS p={ks2:.3f} · σ median: sd(log σ)={sig[0]:.3f} max/med={sig[1]:.1f} ramp_share={sig[2]:.3f}")
    print(f"{NO} epoch table (closure_sha → series): " + " · ".join(f"{k[:10]}…: {len(v)} series" for k, v in epochs.items()))
    if os.path.exists(os.path.join(CERT_DIR, "stable.csv")):
        print(f"{NO} คู่เทียบ v1 (§7.1 · known-defect): "); cert_report_v1()
    print(f"{NO} scope-tag template (script เติมค่า): null={main_null} · α*_dec={a_dec:.4f} · KS ks_units={elig[main_null][1]} · FPR@α*={r*100:.1f}% · max det={max((d[0] for d in det.values()), default=float('nan'))*100:.1f}% · stress Δ={'n/a' if not have(main_null,'h0stress') else f'{dlt*100:+.2f}pp'} · max tie-loss(7 cells)={max((t[0] for t in tl.values()), default=float('nan'))*100:.1f}%")


# ============================ v1 oracle (read-only · RG7 guard) ============================
def cert_stable_chunk(*a, **k):
    """v1 writer ถอดออก — `Scripts/ad4_cert_out/` = oracle read-only (RG7 · E-4) · identifier คงไว้ให้ card §4 อ้างถึงได้"""
    raise RuntimeError("RG7 guard: ห้ามเขียน ad4_cert_out/ (oracle v1 read-only) — ใช้ cert_v2")


def cert_power_cell(*a, **k):
    raise RuntimeError("RG7 guard: ห้ามเขียน ad4_cert_out/ (oracle v1 read-only) — ใช้ cert_v2")


def cert_report_v1():
    rows = [l.strip().split(",") for l in io.open(os.path.join(CERT_DIR, "stable.csv"), encoding="utf-8")]
    ks = {int(r[0]): (float(r[1]), float(r[2])) for r in rows}
    ps = np.array([ks[k][0] for k in sorted(ks)])[:CERT_N]
    q05 = float(np.quantile(ps, 0.05)); a_dec = min(q05, ALPHA_NOM)
    print(f"  [v1 STABLE] N={len(ps)} · q05={q05:.3f} → α*_dec={a_dec:.3f} · rejection@dec ≤:{(ps <= a_dec).mean()*100:.1f}%")
    for ci, (pos_q, rho) in enumerate(POWER_CELLS):
        path = os.path.join(CERT_DIR, f"power_{ci}.csv")
        if not os.path.exists(path): continue
        pv = np.array([float(l.split(",")[1]) for l in io.open(path, encoding="utf-8")])[:CERT_N_POWER]
        print(f"  [v1 cell {ci}] det(<)={(pv < a_dec).mean()*100:.1f}% (≤)={(pv <= a_dec).mean()*100:.1f}%")


# ============================ mode_regress RG1-RG15 ============================
def mode_regress(ad, skip_rg14=False, only_rg14=False, workers=1, worlds=None):
    """RG1-RG15 (§4-v4 SSOT) · synthetic เท่านั้น · ไม่มี real cache (F11)"""
    assert not hasattr(ad, "PAY_EXP_LIN"), "F11: real cache ห้ามถูกสร้างก่อน freeze"
    cs_start = closure_sha()                                             # F1: receipt ผูก closure ตอนเริ่ม
    def _rg14(ad_):
        # v6 (card §4 RG14 · 2026-09-24): comparator = v5-local จริง = หมุน 4-tuple เฉพาะ prefix ของ fold i (fold อื่น s=0) · ประเมินเฉพาะ fold i
        # annual arm = refit_annual ซึ่ง ≡ cache ใต้การหมุนแบบนี้ (base ของ fold i ไม่มีแถวหมุน) — pin เป็น regression ด้วย identity() ด้านล่าง
        # ~~v5 09-09: pair = global rotation + annual_fn=cache~~ = stale-cache path (RG13 class) ไม่ใช่ v5-local (spec defect F1/F2)
        nf = len(ad_.folds)
        def local_perms(perms, i):
            return [perms[j] if j == i else 0 for j in range(nf)]
        def local_S1(w, perms, fn=refit_annual):
            la = []
            for i in range(nf):
                d = ad_.s1_quart(w, local_perms(perms, i), annual_fn=fn, detail=True, folds=(i,))
                la += d["la"]
            return float(np.concatenate(la).mean())                 # pin expression เดียวกัน · ลำดับ (fold, s)
        def pair(w, perms):
            return ad_.s1_quart(w, perms, annual_fn=refit_annual), local_S1(w, perms)
        def identity(w, pv):
            cache_annual = lambda w_, i, rl_, rs_: (w_.DIR_EXP_LIN[i], w_.W_EXP_LIN[i])   # v5-local cache callable = closure (มีตัวตนเฉพาะที่นี่)
            for perms in pv[:3]:
                for i, (Y, tr, te) in enumerate(ad_.folds):
                    rl_, rs_, pL_, pS_ = ad_.apply_perms(w, local_perms(perms, i))
                    _, q_, pre = ad_.fold_seg(te); order = ad_.perm_order(perms[i], len(pre))
                    for a_, b_ in ((rl_, w.rl), (rs_, w.rs), (pL_, w.pL), (pS_, w.pS)):   # F4: ครบ 4-tuple
                        assert np.array_equal(a_[tr], b_[tr]), f"v5-local: base ของ fold {Y} มีแถวหมุน"
                        assert np.array_equal(a_[pre], b_[pre[order]]), f"v5-local: prefix ของ fold {Y} ไม่ถูกหมุนตาม π"   # F3: หมุนจริง
                assert local_S1(w, perms) == local_S1(w, perms, fn=cache_annual), "v5-local: refit ≢ cache (identity F2 ล้ม)"
                # F3 positive control: fold 2016 local ≡ Alt-2 (base ไม่มีแถวหมุนทั้งคู่) · ∃ fold ≥2017 ต่างกัน (Alt-2 base มี prefix หมุนของปีก่อน)
                dg = ad_.s1_quart(w, perms, detail=True)
                g_by = {i: np.concatenate([a for a, f in zip(dg["la"], dg["fold"]) if f == i]) for i in range(nf)}
                l_by = {i: np.concatenate(ad_.s1_quart(w, local_perms(perms, i), detail=True, folds=(i,))["la"]) for i in range(nf)}
                assert np.array_equal(g_by[0], l_by[0]), "positive control: fold 2016 local ≠ Alt-2"
                assert any(not np.array_equal(g_by[i], l_by[i]) for i in range(1, nf)), "positive control: ทุก fold ≥2017 local ≡ Alt-2 (แขนไม่ต่างกัน)"
            return True
        if worlds is not None: _rg14_worker(ad_, worlds, pair)
        else: _rg14_body(ad_, pair, identity, workers)
    annual_fn_ast_check(); ast_guard_selftest(); print("[AST] annual_fn call-site ≠ refit_annual = mode_regress เท่านั้น · positional ≤2 · ไม่มี */**args · def refit_annual 1 แห่ง · ไม่มี rebind/alias · self-test 7 mutation caught ✓")
    rg9_check()
    if only_rg14:
        _rg14(ad); return
    w = as_ad4(synth_stable_world(ad, _rng("ad4_reg", PERM_ROOT))); w.build_exp_caches()
    # RG2 trm(Q1) == tr(fold)
    for i, (Y, tr, te) in enumerate(ad.folds):
        te_idx, q, _ = ad.fold_seg(te)
        trm = ad.dayix < ad.dayix[te_idx[0]] - ad.Nemb
        assert np.array_equal(trm, tr), f"RG2 fold {Y}"
    print("[RG2] trm(Q1) ≡ tr(fold) 5/5 ✓")
    # RG1 segs=(0,) production path → payQ(s=0) == PAY_EXP_LIN[i][:q]
    d0 = ad.s1_quart(w, None, segs=(0,), detail=True)
    for i, (Y, tr, te) in enumerate(w.folds):
        te_idx, q, _ = ad.fold_seg(te)
        la_i = [a for a, f in zip(d0["la"], d0["fold"]) if f == i][0]
        assert np.array_equal(la_i, np.zeros(q)), f"RG1 fold {Y}: payQ(s=0)−payA ≠ 0"
        dpA = d0["dpA"][i][0]
        payQ0 = np.where(dpA[:q] == 1, w.pL[te_idx[:q]], w.pS[te_idx[:q]])
        assert np.array_equal(payQ0, w.PAY_EXP_LIN[i][:q]), f"RG1 fold {Y}: payQ(s=0) ≠ PAY_EXP_LIN[:q]"
    print("[RG1] segment-0 payoff identity บน production path (segs=(0,)) ทุก fold ✓")
    # RG5 identity-π ≡ obs (float equality) ทั้ง rotate_payoff=True/False
    obs_rot = ad.s1_quart(w, None, rotate_payoff=True); obs_leg = ad.s1_quart(w, None, rotate_payoff=False)
    assert obs_rot == obs_leg, "obs(s=0) ต่างกันสองแฟล็ก"
    id_shift = [0] * len(ad.folds); id_order = [np.arange(len(ad.fold_seg(te)[2])) for (_, _, te) in ad.folds]
    for perms in (id_shift, id_order):
        assert ad.s1_quart(w, perms, rotate_payoff=True) == obs_rot, "RG5 identity (rotate)"
        assert ad.s1_quart(w, perms, rotate_payoff=False) == obs_leg, "RG5 identity (legacy)"
    print(f"[RG5] identity-π ≡ obs (float equality) · rotate True/False · s=0 และ π=arange ✓ · obs={obs_rot:+.5f}")
    # RG3/RG4/RG6/RG10/RG11 บน null draw (c1full · s≠0 ทุก fold)
    rng = _rng("ad4_rg4", PERM_ROOT)
    perms = ad.label_perms(rng, "c1full")
    while any(s == 0 for s in perms): perms = ad.label_perms(rng, "c1full")
    xh = hashlib.sha256(w.X.tobytes()).hexdigest()
    rl_p, rs_p, pL_p, pS_p = ad.apply_perms(w, perms)
    for i, (Y, tr, te) in enumerate(w.folds):
        te_idx, q, prefix_idx = ad.fold_seg(te)
        order = ad.perm_order(perms[i], len(prefix_idx))
        assert sorted(order) == list(range(len(prefix_idx))), "π ไม่ใช่ bijection"
        for a, b in ((rl_p, w.rl), (rs_p, w.rs), (pL_p, w.pL), (pS_p, w.pS)):
            assert np.array_equal(a[prefix_idx], b[prefix_idx[order]]), f"RG4 4-tuple fold {Y}"
        assert np.array_equal(rs_p[prefix_idx], -rl_p[prefix_idx]), "RG4 rs == −rl (synthetic)"
    d = ad.s1_quart(w, perms, detail=True)
    for trm, sl, seg, i, s in zip(d["trm"], d["sl"], d["segrows"], d["fold"], d["seg"]):     # F12: object ที่ production ใช้จริง
        Y, tr, te = w.folds[i]; te_idx = np.where(te)[0]
        assert w.dayix[trm].max() < w.dayix[seg[0]] - w.Nemb, f"RG6 embargo fold {Y} s={s}"
        segm = np.zeros(w.n, bool); segm[seg] = True
        assert np.array_equal(te_idx[sl], seg) and np.array_equal(np.where(segm)[0], seg), "RG11 index"
    assert hashlib.sha256(w.X.tobytes()).hexdigest() == xh, "RG3 X-untouched"
    # RG10 two-arm invariant: แถวที่ dp == dpA_draw[sl] → payQ − payA == 0.0 เป๊ะ
    n10 = 0
    for i, (Y, tr, te) in enumerate(w.folds):
        te_idx, q, prefix_idx = ad.fold_seg(te); pos = {v: k for k, v in enumerate(te_idx)}
        dpA = d["dpA"][i][0]
        for s in (1, 2, 3):
            seg = te_idx[s * q:(s + 1) * q] if s < 3 else te_idx[3 * q:]
            trm = w.dayix < w.dayix[seg[0]] - w.Nemb; segm = np.zeros(w.n, bool); segm[seg] = True
            dp = fit_predict(w.X, w.keep_all, trm, segm, rl_p[trm], rs_p[trm], w.dd)
            sl = [pos[r] for r in seg]; la_i = [a for a, f, sg in zip(d["la"], d["fold"], d["seg"]) if f == i and sg == s][0]
            same = dp == dpA[sl]
            assert np.all(la_i[same] == 0.0), f"RG10 fold {Y} s={s}: arm อ่าน array คนละชุด"
            n10 += int(same.sum())
    print(f"[RG3] X-untouched ✓ · [RG4] 4-tuple π เดียวกัน + rs=−rl ✓ · [RG6] embargo ✓ · [RG10] two-arm invariant ({n10} แถว dp==dpA → Δ=0.0) ✓ · [RG11] index ✓")
    # RG13 cache/refit coherence
    w13 = as_ad4(synth_stable_world(ad, _rng("ad4_rg13", PERM_ROOT))); w13.build_exp_caches()
    for i in range(len(w13.folds)):
        dpA, wv = refit_annual(w13, i, w13.rl, w13.rs)
        assert np.array_equal(dpA, w13.DIR_EXP_LIN[i]) and np.array_equal(wv, w13.W_EXP_LIN[i]), f"RG13(ก) fold {i}"
    rl13, rs13, _, _ = ad.apply_perms(w13, perms)
    ok16 = np.array_equal(refit_annual(w13, 0, rl13, rs13)[1], w13.W_EXP_LIN[0])
    okrest = all(not np.array_equal(refit_annual(w13, i, rl13, rs13)[1], w13.W_EXP_LIN[i]) for i in range(1, len(w13.folds)))
    assert ok16 and okrest, f"RG13(ข) conjunction เท็จ: fold2016==cache {ok16} · ∀ fold≥2017 ≠ cache {okrest}"
    print("[RG13] (ก) s=0: refit ≡ cache (dpA + w_vec) ทุก fold ✓ · (ข) s≠0: fold 2016 w_vec == cache ∧ ∀ fold ≥2017 w_vec ≠ cache ✓")
    # RG15 inertness ของ tp1_card.fit_predict(return_w)
    w15 = as_ad4(synth_stable_world(ad, _rng("ad4_rg15", PERM_ROOT)))
    Y, tr, te = w15.folds[0]
    dp_def = fit_predict(w15.X, w15.keep_all, tr, te, w15.rl[tr], w15.rs[tr], w15.dd)
    dp_w, _ = fit_predict(w15.X, w15.keep_all, tr, te, w15.rl[tr], w15.rs[tr], w15.dd, return_w=True)
    assert np.array_equal(dp_def, dp_w), "RG15 return_w ไม่ inert"
    sha = hashlib.sha256(dp_def.astype(np.int64).tobytes()).hexdigest()
    assert sha == RG15_BASELINE_SHA, f"RG15 baseline sha เปลี่ยน: {sha[:16]} ≠ {RG15_BASELINE_SHA[:16]}"
    z = np.zeros(w15.NF, bool)
    assert np.array_equal(fit_predict(w15.X, z, tr, te, w15.rl[tr], w15.rs[tr], w15.dd), w15.dd[te]), "RG15 keep=zeros default ≠ dd[te]"
    try:
        fit_predict(w15.X, z, tr, te, w15.rl[tr], w15.rs[tr], w15.dd, return_w=True); raise AssertionError("RG15: keep=zeros + return_w ต้อง raise")
    except ValueError:
        pass
    print(f"[RG15] fit_predict default ≡ return_w[0] · sha256 == baseline {sha[:12]}… · keep=zeros → dd[te] · return_w+zeros → raise ✓")
    # RG12 integer-lattice + boundary
    pgrid = np.arange(1, 101) / 100
    ku = ks_units_int(np.tile(pgrid, 4)); assert isinstance(ku, int) and ku == 0
    boundary = np.concatenate([np.full(KS_T_UNITS, 0.01), pgrid.repeat(4)[:400 - KS_T_UNITS]])   # C_1 = 23+4 → units = (27·100 − 1·400) = 2300 = t·100 พอดี
    ku_b = ks_units_int(boundary)
    assert ku_b == KS_T_UNITS * 100 and not (ku_b > KS_T_UNITS * 100), f"RG12 boundary: ks_units={ku_b} ต้อง == {KS_T_UNITS*100} และจัด eligible"
    print(f"[RG12] ks_units int ✓ · boundary ks_units == KS_T_UNITS·100 = {ku_b} → eligible (> strict) ✓")
    # RG12 v6 (C′ · F8 positive control): rule-level · natural ties บน STABLE ต้องไม่ raise · collapse ที่สร้างเองต้อง raise (stable) / flag (h0)
    # E10: rule-level ที่ B0 production (99) + 19 · ตัวอย่างค้าน F1 (ค่าคงที่ ≠ obs ที่ float sd ≠ 0)
    for B_, c_, o_ in ((B0_CAL, 0.3, 0.1), (B0_CAL, 0.1, 0.2), (19, 0.1, 0.2), (9, 0.3, 0.1)):
        assert AD4.rg12_code(np.full(B_, c_), o_, False) == 3, f"RG12 rule: const {c_} ≠ obs {o_} (B={B_}) ต้อง = รหัส 3"
    assert AD4.rg12_code(np.full(B0_CAL, 0.1), 0.1, False) == 2 and AD4.rg12_code(np.full(B0_CAL, 0.0), 0.0, True) == 1, "RG12 rule: all==obs → รหัส 2 (la≢0) / 1 (la≡0)"
    assert AD4.rg12_code(np.full(B0_CAL, 0.0), 0.0, False) == 2, "RG12 rule: obs=0 จากการหักล้าง (la≢0) ต้อง = รหัส 2 ไม่ใช่ 1 (E8)"
    assert AD4.rg12_code(np.array([0.0] * 50 + list(np.linspace(-0.2, 0.3, 49))), 0.0, True) == 0, "RG12 rule: atoms + ties ธรรมชาติ ≠ collapse"
    wpc = as_ad4(synth_stable_world(ad, _rng("engrg12_stable_2", PERM_ROOT))); wpc.build_exp_caches()   # world จาก Engineer probe 09-24 (n_ties 24/99 · obs=0 · p_ge .62 p_gt .38)
    rpc = ad.p_one(wpc, "engrg12_stable_2_p", B0=B0_CAL, variant="c1full", world="stable")
    assert rpc["rg12_collapse"] == 0 and rpc["n_ties"] == 24 and rpc["obs_zero"] == 1, f"RG12 F8: natural-ties world ต่างจาก probe (n_ties={rpc['n_ties']} obs_zero={rpc['obs_zero']})"
    assert f"{rpc['p']:.2f}" == "0.62" and f"{rpc['p_gt']:.2f}" == "0.38", f"RG12 F8: p_ge/p_gt {rpc['p']:.2f}/{rpc['p_gt']:.2f} ≠ probe .62/.38"
    # F8(ค) + E14: collapse ที่สร้างผ่าน production p_one ทั้ง 3 รหัส × 3 เส้นทาง (stable raise · h0cal flag · main flag + p_ge ตามที่คำนวณ)
    wh_c = as_ad4(synth_h0_world(ad, _rng("ad4_h0c_reg", PERM_ROOT))); wh_c.build_exp_caches()
    obs_c = ad.s1_quart(wh_c, None)
    frng = _rng("ad4_rg12_fix", PERM_ROOT); fix_hi = fix_lo = None
    while fix_hi is None or fix_lo is None:                               # s-vector ตายตัว 2 ชุดคร่อม obs (E14-ii)
        pv_ = ad.label_perms(frng, "c1full"); s_ = ad.s1_quart(wh_c, pv_)
        if s_ > obs_c and fix_hi is None: fix_hi = (pv_, s_)
        if s_ < obs_c and fix_lo is None: fix_lo = (pv_, s_)
    assert fix_hi[1] != obs_c and fix_lo[1] != obs_c, "F8: S1(fixed) ต้อง ≠ obs (E14-i)"
    orig_s1 = ad.s1_quart
    cases = [(wpc, "engrg12_stable_2_p", None, 1, 1.0), (wh_c, "ad4_reg_pone", None, 2, 1.0),
             (wh_c, "ad4_reg_pone", fix_hi[0], 3, 1.0), (wh_c, "ad4_reg_pone", fix_lo[0], 3, 1 / 20)]
    try:
        for w_c, tag_c, fix_, code_x, p_x in cases:
            # fix_=None → ทุก null draw = obs (รหัส 1/2) · fix_=vector → ทุก null draw = S1(fixed) ≠ obs (รหัส 3)
            ad.s1_quart = (lambda w_, perms=None, detail=False, f_=fix_: orig_s1(w_, None if (perms is None or f_ is None) else f_, detail=detail))
            try:
                ad.p_one(w_c, tag_c, B0=19, variant="c1full", world="stable")
                raise AssertionError(f"RG12 F8: รหัส {code_x} บน stable ต้อง raise RG12Collapse")
            except RG12Collapse:
                pass
            for wd_ in ("h0cal", "main"):
                r_ = ad.p_one(w_c, tag_c, B0=19, variant="c1full", world=wd_)
                assert r_["rg12_collapse"] == code_x and abs(r_["p"] - p_x) < 1e-12, f"RG12 F8: {wd_} ได้รหัส {r_['rg12_collapse']} p={r_['p']} ≠ คาด {code_x}/{p_x}"
    finally:
        del ad.s1_quart
    print(f"[RG12] v6 C′: natural ties (engrg12_stable_2 · n_ties={rpc['n_ties']} atom_max={rpc['atom_max']} p_ge={rpc['p']:.2f} p_gt={rpc['p_gt']:.2f}) ไม่ raise ✓ · "
          f"rule B0=99/19/9 ✓ · collapse ที่สร้าง รหัส 1 (obs≡0) / 2 (obs={obs_c:+.4f}) / 3 hi ({fix_hi[1]:+.4f} → p=1) / 3 lo ({fix_lo[1]:+.4f} → p=.05): stable → raise · h0cal/main → flag + p_ge ✓")
    # RG7 v1 oracle (in-memory · legacy path · 6 ทศนิยม)
    t0 = time.time()
    pins = [("stable", 0, "0.190000", "-0.000147"), ("stable", 1, "0.040000", "0.020019"), ("flip0", 0, "0.520000", None)]
    for kind, k, p_pin, nm_pin in pins:
        if kind == "stable":
            wo = as_ad4(synth_stable_world(ad, _rng(f"ad4_cert_s_{k}", PERM_ROOT))); wo.build_exp_caches()
            obs, p, nm, q95 = ad.p_one_legacy(wo, f"ad4_certp_{k}")
        else:
            wo = as_ad4(intra_flip_world(ad, _rng(f"ad4_pw_0_{k}", PERM_ROOT), pos_q=1, rho=0.10)); wo.build_exp_caches()
            obs, p, nm, q95 = ad.p_one_legacy(wo, f"ad4_pwp_0_{k}")
        assert f"{p:.6f}" == p_pin, f"RG7 {kind} k={k}: p {p:.6f} ≠ {p_pin}"
        if nm_pin: assert f"{nm:.6f}" == nm_pin, f"RG7 {kind} k={k}: nm {nm:.6f} ≠ {nm_pin}"
        print(f"[RG7] oracle {kind} k={k}: p={p:.6f} nm={nm:.6f} ✓ ({time.time()-t0:.0f}s)")
    # H0-C / stress world smoke (โครงสร้าง) + RG12 degeneracy exercise ผ่าน p_one B0=19
    wh = as_ad4(synth_h0_world(ad, _rng("ad4_h0c_reg", PERM_ROOT))); wh.build_exp_caches()
    pref = _prefix_mask(ad)
    ws = as_ad4(synth_h0_stress_world(ad, _rng("ad4_stress_reg", PERM_ROOT)))
    print(f"[worlds] H0-C prefix rows={int(pref.sum())} (labels noise) · stress σ: sd(log σ)={ws.sigma_stats[0]:.3f} max/med={ws.sigma_stats[1]:.1f} ramp_share={ws.sigma_stats[2]:.3f}")
    r = ad.p_one(wh, "ad4_reg_pone", B0=19, variant="c1full", world="h0cal")
    print(f"[smoke] p_one(H0-C · B0=19) obs={r['obs']:+.4f} p={r['p']:.2f} null_mean={r['null_mean']:+.4f} n_distinct={r['n_distinct']} · schema keys={len(r)}")
    assert set(SCHEMA_BASE.split(",")[2:]) <= set(r), "schema base ไม่ครบ"
    if skip_rg14:
        print("[RG14] SKIPPED (--skip-rg14) — regress ยังไม่ครบ RG1-RG15 · ต้องรัน `rg14` แยก")
    else:
        _rg14(ad)
    print("[regress] RG1-RG13 · RG15 PASS" + (" · RG14 SKIPPED" if skip_rg14 else " · RG14 PASS"))
    write_receipt("regress", cs_start)


RG14_MARK = "@RG14 "
def _rg14_world(ad, tag, pair_fn, identity=None):
    """ค่าของ 1 world (deterministic ต่อ tag) → entry ของ checkpoint · identity = ตรวจ v5-local บน world นี้ก่อน"""
    w = as_ad4(synth_stable_world(ad, _rng(tag, PERM_ROOT), rho=0.10, nsig=4)); w.build_exp_caches()
    rng = _rng(f"{tag}_p", PERM_ROOT)
    pv = [ad.label_perms(rng, "c1full") for _ in range(B0_CAL)]
    if identity is not None:
        identity(w, pv)
        print("  [RG14] identity: v5-local base untouched ทุก fold · local-refit ≡ local-cache (3 draws) ✓", flush=True)
    pairs = [pair_fn(w, p) for p in pv]                                   # pair จาก mode_regress → (S1 Alt-2, S1 v5-local)
    n_refit = np.array([a for a, _ in pairs]); n_local = np.array([b for _, b in pairs])
    for nm_, arr_ in (("Alt-2", n_refit), ("v5-local", n_local)):         # v6 C′: non-degeneracy = n_distinct ≥ 2 (exact · ไม่ใช้ float sd) · atoms ธรรมชาติ ≠ degenerate · emit · ไม่ข้าม world
        if len(np.unique(arr_)) < 2:
            raise AssertionError(f"RG14 {tag}: แขน {nm_} collapse (n_distinct=1) — FAIL-loud")
    atom = lambda a_: int(np.unique(a_, return_counts=True)[1].max())
    return {"dsd": float(n_refit.std(ddof=1) - n_local.std(ddof=1)),
            "dq95": float(np.quantile(n_refit, .95, method="linear") - np.quantile(n_local, .95, method="linear")),
            "sd_alt2": float(n_refit.std(ddof=1)), "sd_v5local": float(n_local.std(ddof=1)),
            "q95_alt2": float(np.quantile(n_refit, .95, method="linear")), "q95_v5local": float(np.quantile(n_local, .95, method="linear")),
            "nd_alt2": int(len(np.unique(n_refit))), "nd_v5local": int(len(np.unique(n_local))), "atom_alt2": atom(n_refit), "atom_v5local": atom(n_local), "closure_sha": closure_sha()}


def _rg14_worker(ad, tags, pair_fn):
    """ลูกของ _rg14_body: คำนวณ world ที่ได้รับ → 1 บรรทัด JSON ต่อ world ทาง stdout · ไม่เขียนไฟล์ · ข้อผิดส่งชนิด + ข้อความให้แม่ raise (classifier อ่าน LOG ของแม่)"""
    import select, traceback
    for tag in tags:
        if select.select([sys.stdin], [], [], 0)[0]: return               # แม่ปิด stdin (ล้มแล้ว หรือแม่ตาย) → ไม่เริ่ม world ใหม่
        try: assert tag in RG14_TAGS, f"tag นอกชุด {tag}"; m = {"tag": tag, "entry": _rg14_world(ad, tag, pair_fn)}
        except Exception as e: m = {"tag": tag, "error": "MemoryError" if isinstance(e, MemoryError) else type(e).__name__, "msg": str(e)}; traceback.print_exc()
        print(RG14_MARK + json.dumps(m, ensure_ascii=False), flush=True)
        if "error" in m: raise SystemExit(1)


def _rg14_body(ad, pair_fn, identity=None, workers=1):
    """RG14 v5-local paired prediction (§4): W=50 worlds RG14_TAGS · s-vector เดียวกันต่อ world · B0=99 · Δsd = sd(Alt-2)−sd(v5-local) · Δq95
    raise ⟺ upper 95% t-CI (df=W−1) ของ paired mean ทั้ง Δsd และ Δq95 < 0 (BOTH) · point flip = report
    (เรียกได้จาก mode_regress เท่านั้น — closure v5-local อยู่ใน mode_regress · ฟังก์ชันนี้รับ callable ผ่าน argument)"""
    from scipy.stats import t as tdist
    W = len(RG14_TAGS); t0 = time.time()
    # checkpoint ต่อ world (option A 2026-09-09 · หลัง background job ถูก kill ที่ 27/50 เพราะ memory ระบบ): ค่า deterministic ต่อ tag → resume ได้ · เขียนทั้งไฟล์ผ่าน .tmp → os.replace
    ck_dir = os.path.join(CERT_DIR_V2, "rg14"); os.makedirs(ck_dir, exist_ok=True)
    ck_path = os.path.join(ck_dir, "checkpoint_v6.json")                 # v6 · ไฟล์ 09-09 (gate ผิด) = checkpoint_stalecache_0909.json (known-result)
    ck = json.load(io.open(ck_path, encoding="utf-8")) if os.path.exists(ck_path) else {}
    cs_now = closure_sha(); tagset = set(RG14_TAGS)
    for t_, e_ in ck.items():                                             # F7: resume ต้อง code เดิม + tag อยู่ในชุดที่ pin
        if t_ not in tagset or e_.get("closure_sha") != cs_now:
            raise RuntimeError(f"RG14 checkpoint {t_}: closure/tag ไม่ตรง (entry {str(e_.get('closure_sha'))[:12]} vs now {cs_now[:12]}) — ลบ checkpoint_v6.json แล้วรันใหม่")
    todo = [t_ for t_ in RG14_TAGS if t_ not in ck]
    for wi, tag in enumerate(RG14_TAGS):
        if tag in ck: print(f"  [RG14] world {wi+1}/{W} Δsd={ck[tag]['dsd']:+.5f} Δq95={ck[tag]['dq95']:+.5f} (checkpoint)", flush=True)
    def keep(tag, e_):                                                    # ผู้เขียน checkpoint + บรรทัดสดมีที่เดียว = ตัวแม่ (judge อ่านบรรทัดสดเทียบ checkpoint เหมือนเดิม)
        if tag in ck or tag not in tagset or e_["closure_sha"] != cs_now: raise RuntimeError(f"RG14 worker: ผลของ {tag} ซ้ำ/นอกชุด/closure ไม่ตรง")
        ck[tag] = e_; tmp = ck_path + ".tmp"
        with io.open(tmp, "w", encoding="utf-8", newline="\n") as f: json.dump(ck, f, ensure_ascii=False, indent=1)
        os.replace(tmp, ck_path)
        print(f"  [RG14] world {RG14_TAGS.index(tag)+1}/{W} Δsd={e_['dsd']:+.5f} Δq95={e_['dq95']:+.5f} · distinct {e_['nd_alt2']}/{e_['nd_v5local']} atom {e_['atom_alt2']}/{e_['atom_v5local']} · {time.time()-t0:.0f}s (checkpoint {len(ck)}/{W})", flush=True)
    shares = [todo[j::workers] for j in range(workers)]                   # ค่าของ world ขึ้นกับ tag เท่านั้น → การแบ่งไม่เปลี่ยนผล · แม่ = share 0 (มี identity ที่ world แรก)
    kids = [(sh, subprocess.Popen([sys.executable, "-u", "-I", "-B", os.path.abspath(__file__), "rg14", "--worlds=" + ",".join(sh)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8"))
            for sh in shares[1:] if sh]                                   # stderr = ของแม่ (LOG) · group/environ เดียวกับแม่ → supervisor เห็นเป็น descendant · ไม่มีการส่ง signal ที่นี่
    err, oom = None, False
    def fail(e):                                                          # เหตุแรกเท่านั้น · พิมพ์ทันที · ปิด stdin ของลูกทุกตัว = "จบ world ปัจจุบันแล้วหยุด" (แม่รอไม่เกิน ~1 world < cpu_stall)
        nonlocal err
        if err is None: err = e; print(f"  [RG14] หยุด: {type(e).__name__}: {e}", flush=True)
        for _, p_ in kids: p_.stdin.close()
    try:
        for n_, tag in enumerate(shares[0]): keep(tag, _rg14_world(ad, tag, pair_fn, identity if n_ == 0 else None))
    except Exception as e: fail(e)                                        # รอลูกจบก่อน raise (ไม่ทิ้ง process ค้าง)
    for sh, p in kids:
        out = p.stdout.read(); rc_ = p.wait(); oom |= rc_ == -9
        try:
            got = [json.loads(l[len(RG14_MARK):]) for l in out.splitlines() if l.startswith(RG14_MARK)]
            for g in got:
                if "error" in g: raise {"AssertionError": AssertionError, "MemoryError": MemoryError}.get(g["error"], RuntimeError)(g["msg"])
                keep(g["tag"], g["entry"])
            if err is None and (rc_ != 0 or [g["tag"] for g in got] != sh): raise RuntimeError(f"RG14 worker rc={rc_} ส่งผล {len(got)}/{len(sh)} world")
        except Exception as e: fail(e)
    if oom and isinstance(err, RuntimeError): sys.exit(137)               # ลูกถูก SIGKILL → rc เดียวกับ process เดี่ยวที่ถูก OOM-kill · classifier ยังต้องเห็น oom_kill เพิ่มจึงเป็น INFRA
    if err is not None: raise err
    if set(ck) != tagset: raise RuntimeError(f"RG14: ครบ {len(ck)}/{W} world")
    dsd, dq = [ck[t_]["dsd"] for t_ in RG14_TAGS], [ck[t_]["dq95"] for t_ in RG14_TAGS]
    tc = tdist.ppf(0.975, W - 1); res = {}
    for name, arr in (("Δsd", np.array(dsd)), ("Δq95", np.array(dq))):
        m, se = arr.mean(), arr.std(ddof=1) / np.sqrt(W)
        res[name] = (m, se, tc * se, m + tc * se)
        print(f"[RG14] {name}: mean={m:+.6f} SE={se:.6f} CI±={tc*se:.6f} upper={m+tc*se:+.6f} · |mean|/SE={abs(m)/se:.2f}{' ⇒ inconclusive (report เท่านั้น)' if abs(m)/se < 2 else ''}")
    both = all(v[3] < 0 for v in res.values())
    if both:
        raise AssertionError("RG14 raise: upper t-CI ของ paired mean < 0 ทั้ง Δsd และ Δq95 (BOTH · หลักฐานค้านกลไก)")
    print("[RG14] PASS (ไม่ raise) · point flip = report เท่านั้น")
    write_receipt("rg14", cs_now)


# ============================ regress receipt (F8 · v6) ============================
RECEIPT = os.path.join(CERT_DIR_V2, "regress_receipt.json")


def write_receipt(part, cs_start):
    """part ∈ {regress, rg14} · ผูก closure_sha ที่จับตอนเริ่มรัน + SPEC_SHA (F1 v6 review) · closure เปลี่ยนระหว่างรัน = ไม่ออก receipt"""
    os.makedirs(CERT_DIR_V2, exist_ok=True)
    cs = closure_sha()
    assert cs == cs_start, f"closure เปลี่ยนระหว่างรัน ({cs_start[:12]} → {cs[:12]}) — receipt ไม่ออก · รันใหม่"
    r = json.load(io.open(RECEIPT, encoding="utf-8")) if os.path.exists(RECEIPT) else {}
    if r.get("closure_sha") != cs or r.get("SPEC_SHA") != SPEC_SHA:
        r = {"closure_sha": cs, "SPEC_SHA": SPEC_SHA, "regress": False, "rg14": False}
    r[part] = True; r[part + "_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    tmp = RECEIPT + ".tmp"
    with io.open(tmp, "w", encoding="utf-8", newline="\n") as f: json.dump(r, f, ensure_ascii=False, indent=1)
    os.replace(tmp, RECEIPT)
    print(f"[receipt] {part} ✓ · closure {cs[:12]}… · SPEC_SHA {SPEC_SHA[:12]}… · regress={r['regress']} rg14={r['rg14']}")


def require_receipt():
    """cert_chunk/pilot ต้องเห็น regress RG1-RG15 PASS บน closure + SPEC_SHA เดียวกัน (card :14 N7 gates ก่อนรัน · F8)"""
    assert os.path.exists(RECEIPT), "ไม่มี regress receipt — รัน `regress --skip-rg14` และ `rg14` ให้ PASS ก่อน"
    r = json.load(io.open(RECEIPT, encoding="utf-8"))
    assert r.get("closure_sha") == closure_sha() and r.get("SPEC_SHA") == SPEC_SHA, "regress receipt ไม่ตรง code/spec ปัจจุบัน — รัน regress ใหม่"
    assert r.get("regress") and r.get("rg14"), f"regress ยังไม่ครบ: regress={r.get('regress')} rg14={r.get('rg14')}"


# ============================ pilot (§7(9)) ============================
def pilot(ad, k0, k1):
    """plumbing/timing เท่านั้น · persist chunk h0pilot (excluded จากทุกสถิติ · ห้ามลบ) · ไม่ print q05"""
    cert_chunk(ad, "c1full", "h0pilot", None, k0, k1)


# ============================ main (card :144 ขั้น 4a · E-12) ============================
# ลำดับ phase · rc · record · โมฆะ = host19_main_state.main_drive (ที่เดียว) · ที่นี่มีเฉพาะ: โหลด+ตัวตน (open_store) · gate (check) · การคำนวณ (compute)
FROZEN_DIR = os.path.join(os.path.dirname(HERE), "Research", "ad4_frozen_cert", "c1full")   # สำเนาไบต์เดียวกันของ chunk ที่ OPERATIVE อ่าน
MAIN_PROBES = (("h0cal", None, 0), ("flip", 0, 0), ("stable", None, 0))      # triple ที่ pin (card :114 Rec-4)
MAIN_SLOTS = {0: "", 1: "Q≡A ทุกแถวบน real (la ≡ 0)", 2: "Q−A ≠ 0 แต่ไม่เปลี่ยนเมื่อหมุน label — test ไม่มี resolution",
              3: "null เป็นค่าเดียว ≠ obs: p ∈ {1/(B+1), 1} (one-bit) · q95 = ค่าคงที่ (degenerate) · ไม่มี power"}   # card :144 E-12(b)


class GateError(Exception):
    """phase-0 ไม่ผ่าน (raise ไม่ใช่ assert: assert ถูกตัดใต้ python -O)"""


def data_hash(ad):
    """card :144 [G2 · G3]: X (<f8 + shape) · dayix (<i8) · yr (utf-8 คั่น LF) · Nemb (<i8) · rl · rs · pL · pS (<f8) ต่อกันตามลำดับนี้"""
    h = hashlib.sha256(); h.update(np.ascontiguousarray(ad.X, "<f8").tobytes()); h.update(str(ad.X.shape).encode())
    h.update(np.ascontiguousarray(ad.dayix, "<i8").tobytes()); h.update("\n".join(str(y) for y in ad.yr).encode("utf-8")); h.update(np.array([ad.Nemb], "<i8").tobytes())
    for a in (ad.rl, ad.rs, ad.pL, ad.pS): h.update(np.ascontiguousarray(a, "<f8").tobytes())
    return h.hexdigest()


def main_gate_pins(fc, frozen_dir):
    """re-derive คำตัดสินของ certify จาก chunk ที่ pin ด้วยสูตรเดียวกับ cert_report_v2 → เทียบ FROZEN_CERT ทุกค่า"""
    P = {}
    for fn, sha in fc["chunks_operative"]:
        raw = io.open(os.path.join(frozen_dir, fn), "rb").read()
        if hashlib.sha256(raw).hexdigest() != sha: raise GateError(f"{fn}: sha ≠ pin")
        ln = raw.decode("utf-8").split("\n"); hf = json.loads(ln[0][2:]); cols = ln[1][len("# schema: "):].split(",")
        if hf["variant"] != fc["null_of_main"] or hf["closure_sha"] != fc["closure_sha_cert"] or hf["card_sha_runtime"] != SPEC_SHA_CERT: raise GateError(f"{fn}: header ไม่ใช่ของ certify ที่ pin")
        for l in ln[2:]:
            if not l.strip(): continue
            row = dict(zip(cols, l.split(","))); k = int(row["k"]); d = P.setdefault((hf["world"], None if hf["cell"] == "" else hf["cell"]), {})
            if k in d: raise GateError(f"{fn}: k={k} ซ้ำ")
            d[k] = (float(row["p"]), int(row["rg12_collapse"]))
    need = {("h0cal", None): CERT_N, ("h0val", None): CERT_N, **{("flip", c): CERT_N_POWER for c in range(len(POWER_CELLS))}}
    if {k: sorted(v) for k, v in P.items()} != {k: list(range(n)) for k, n in need.items()}: raise GateError("chunk ที่ pin ไม่ครบชุด OPERATIVE")
    col = lambda key, i: np.array([P[key][k][i] for k in sorted(P[key])])
    c, v = ("h0cal", None), ("h0val", None)
    el, ku, ncol, pooled = decide_eligibility(col(c, 0), col(v, 0), col(c, 1), col(v, 1)); q05, a_dec, thr = decide_alpha(pooled)
    mx = max(int((decide_ranks(col(("flip", i), 0)) <= thr).sum()) for i in range(len(POWER_CELLS)))
    got = {"eligible": el, "ks_units": int(ku), "collapse_rows": ncol, "thr_rank": thr, "max_det_rank": mx, "branch": decide_branch(mx / CERT_N_POWER, a_dec)}
    bad = [k for k, x in got.items() if fc[k] != x] + [k for k, x in (("q05", q05), ("alpha_dec", a_dec)) if not abs(fc[k] - x) < 1e-9]
    if bad: raise GateError(f"FROZEN_CERT ไม่ตรงกับที่ derive ใหม่: {bad}")
    if not el or got["branch"] != "ESTIMATION": raise GateError("certify ไม่ได้ให้ main รัน")


def main_probe_row(ad, world, cell, k, variant):
    """แถวของ chunk ที่คำนวณใหม่ใน memory (ห้าม cert_chunk: เขียนไฟล์) → [string ทุก field ตาม schema]"""
    w = make_world(ad, world, cell, k); w.build_exp_caches(); tag = null_tag(variant, world, cell, k)
    r = ad.p_one(w, tag, B0=B0_CAL, variant=variant, world=world)
    return [str(k), tag] + [fmt_field(r[c]) for c in schema_for(world).split(",")[2:]]


def d_acf(w, max_lag=40):
    """d-ACF post-freeze (card :50/:127/:144 · NON-OPERATIVE descriptive · ไม่เลือก b ไม่เข้า verdict): d = rl − rs เฉลี่ยรายวัน · สูตรและ cutoff เดียวกับ ad1_card.mode_acf (R/feature-ACF)"""
    from ad1_card import ACF_CUT
    v = w.rl - w.rs; _, inv = np.unique(w.dayix, return_inverse=True); s = np.bincount(inv, weights=v) / np.bincount(inv); s = (s - s.mean()) / (s.std() + 1e-12)
    ac = [float(np.mean(s[:-L] * s[L:])) for L in range(1, max_lag + 1)]; hit = [L for L, a in enumerate(ac, 1) if abs(a) < ACF_CUT]
    return {"cut": ACF_CUT, "first_lag_below_cut": hit[0] if hit else None, "n_days": int(len(s)), "acf": ac}


def main_check(ad, fc, frozen_dir=FROZEN_DIR):
    """gate ของ phase-0 (card :144 · N7) · รันเฉพาะเมื่อจะคำนวณจริง"""
    if not __debug__: raise GateError("python -O ตัด assert ของ gate ที่ใช้ร่วม")
    if os.environ.get("OPENBLAS_NUM_THREADS") != "1": raise GateError("threads ≠ 1")
    annual_fn_ast_check(); rg9_check(verbose=False); require_receipt()
    if card_sha_runtime() != SPEC_SHA: raise GateError("card ≠ SPEC_SHA")
    main_gate_pins(fc, frozen_dir)
    if [tuple(x[:3]) for x in fc["probe3"]] != list(MAIN_PROBES): raise GateError("probe3 ไม่ใช่ triple ของ card :114")
    for world, cell, k, want in fc["probe3"]:
        if main_probe_row(ad, world, cell, k, fc["null_of_main"]) != want.split(","): raise GateError(f"code drift: {world}/{cell}/{k} ไม่ตรงที่ 6 ทศนิยม")


def main_compute(ad, w, fc, tag, world="main", b_perm=B_PERM, b_esc=B_ESC):
    """phase-1 → ผลทั้งหมดของ test (p · verdict · readout · slot) · ไม่ print/เขียนอะไร · w = ad ที่ main · world สังเคราะห์ = test เท่านั้น
    escalation: เรียก p_one ใหม่ด้วย B = b_esc และ tag เดิม → rng เดิม → b_perm draw แรก = list เดิม (จ่าย perm ซ้ำ แลกกับไม่แตะ code path ที่ certify แล้ว)"""
    variant, a_dec = fc["null_of_main"], fc["alpha_dec"]
    one = lambda b: ad.p_one(w, tag, B0=b, variant=variant, world=world)
    zero = ad.s1_quart(w, [0] * len(w.folds)); r = r0 = one(b_perm); B = b_perm
    if a_dec / 2 <= r0["p"] <= 2 * a_dec: r, B = one(b_esc), b_esc
    if not (zero == r0["obs"] == r["obs"]): raise RuntimeError("in-run identity: S1 ของ zero-shift / obs ไม่เท่ากันทุก bit")
    if not all(np.isfinite(r[c]) for c in ("obs", "null_mean", "null_q95")): raise ValueError("S1/null ไม่ finite")   # NaN ใน obs ให้ p = 1/(B+1) เงียบ
    rank = int(round(r["p"] * (B + 1))); thr = int(np.floor(a_dec * (B + 1))); code = r["rg12_collapse"]           # rank rule เดียวกับ certify (§0 N4)
    return {"p": r["p"], "B": B, "rank": rank, "thr_rank": thr, "alpha_dec": a_dec, "verdict": "p < α*_dec" if rank <= thr else "p ≥ α*_dec",
            "p_first": r0["p"], "B_first": b_perm, "escalated": B != b_perm, "obs": r["obs"], "null_mean": r["null_mean"],
            "obs_minus_null": r["obs"] - r["null_mean"], "null_q95": r["null_q95"], "collapse_code": code, "scope_slot": MAIN_SLOTS[code],
            "d_acf": d_acf(w), "branch": fc["branch"], "variant": variant, "world": world, "tag": tag,
            "n_rows": int(sum(len(ti) - q for ti, q, _ in (ad.fold_seg(f[2]) for f in w.folds))), "readout": r,
            "threads": os.environ.get("OPENBLAS_NUM_THREADS"), "numpy": np.__version__, "argv": sys.argv[1:], "warnoptions": list(sys.warnoptions)}


def mode_main():
    """→ rc 0/70/71/72 (host19_main_state) · ไม่มีค่าจาก real ใน stdout/stderr"""
    import contextlib
    import host19_state as S
    MS = S.main_rules(); st, run = {}, {}
    def open_store():
        if not FROZEN_CERT:
            print("⛔ freeze gate: ต้อง certify → pin FROZEN_CERT + วินสั่ง commit ก่อนรัน main", file=sys.stderr); raise GateError("FROZEN_CERT ว่าง")
        run.update(run_id=os.environ["TRELLIS_RUN_ID"], run_dir=os.environ["TRELLIS_RUNDIR"], rules=MS.rules_sha())   # ไม่ผ่าน runner = KeyError = phase-0
        ad = st["ad"] = AD4.__new__(AD4)
        with contextlib.redirect_stdout(io.StringIO()): AD1.__init__(ad)
        cl = closure_sha(); ident = {"closure_sha": cl, "SPEC_SHA": SPEC_SHA, "data_hash": data_hash(ad), "tag": S.MAIN_TAG}
        return MS.FileStore(S.main_record_dir(cl, SPEC_SHA), ident, S.write_json_atomic, S.read_json)
    def check():
        try: main_check(st["ad"], FROZEN_CERT, FROZEN_DIR)
        except GateError as e: print(f"[main] gate: {e}", file=sys.stderr); raise   # ข้อความของ GateError มีเฉพาะชื่อไฟล์/ชื่อ pin ของ certify
    return MS.main_drive(open_store, check, run, lambda: main_compute(st["ad"], st["ad"], FROZEN_CERT, S.MAIN_TAG),
                         lambda m: print(m, flush=True))


# ---- pin block (commit spec 8271163 → v6 re-entry 09-24: SPEC_SHA reseal ด้วย pin_ad4.py --seal · trail = Progress Log · card §7(11)(12)(12b) · §0 N2 · N11 freeze · วินสั่ง apply 2026-09-09) ----
SPEC_SHA    = "e8994943083347f862939e1efab45951ca27cff579382de003793e041dc1e8a1"              # sha256(LF-normalized card ณ commit spec) · seal/check = Scripts/pin_ad4.py (--seal/--check) · verify = card_scan.py --require-pin · ห้ามเขียนกลับลง card
SPEC_SHA_CERT = "98f2e73b2202f77d29c102e27103afa57cca9ff39fd837fb11ce0ebddaf82bbb"          # §0 N11 [G2]: SPEC_SHA ณ certify = card_sha_runtime ของทุก chunk v2 · --seal ไม่แตะ
KS_T_UNITS  = 23                     # eng16_ks.py part A · N=400 · B=200,000 · seed 20260903 · integer-lattice (t = 23/400)
KS_ACHIEVED = 0.0475                 # achieved false-flag @t · integer convention · atom ที่ t = 1.26%
RG14_TAGS   = tuple(f"ad4_rg14_w{k}" for k in range(50, 100))   # §7(12b) W=50 · v6: w50..w99 (w0..w49 ใช้กับ gate v5 แล้ว · w0..w10 เห็น contrast ที่ถูกแล้ว) · world = synth_stable_world(ad, _rng(tag, PERM_ROOT), rho=.10, nsig=4)

if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    mode = sys.argv[1] if len(sys.argv) > 1 else "regress"
    args = [a for a in sys.argv[2:] if not a.startswith("--")]
    if mode == "cert_report_v2":
        cert_report_v2(); sys.exit(0)
    if mode == "cert_report":
        cert_report_v1(); sys.exit(0)
    if mode == "main": sys.exit(mode_main())                                # โหลด real ใน open_store (phase-0) · ก่อนโหลดของ mode อื่น
    ad = AD4.__new__(AD4)
    AD1.__init__(ad)
    print(f"[AD4] v2 · SPEC_SHA {SPEC_SHA[:12]}… · card_sha_runtime {card_sha_runtime()[:12]}… · closure {closure_sha()[:12]}… · threads={os.environ.get('OPENBLAS_NUM_THREADS','?')} · quarterly-on-real ⛔ (synthetic เท่านั้น)")
    if mode == "regress":
        mode_regress(ad, skip_rg14="--skip-rg14" in sys.argv)
    elif mode == "rg14":
        opt = dict(a.split("=", 1) for a in sys.argv[2:])                  # --workers=N (runner) · --worlds=tag,… (ลูกของ _rg14_body เท่านั้น)
        if set(opt) - {"--workers", "--worlds"} or len(opt) > 1: raise SystemExit(f"rg14 args: {sys.argv[2:]}")
        mode_regress(ad, only_rg14=True, workers=int(opt.get("--workers", 1)), worlds=opt["--worlds"].split(",") if "--worlds" in opt else None)
    elif mode == "cert_v2":
        if len(args) == 5: variant, world, cell, k0, k1 = args[0], args[1], int(args[2]), int(args[3]), int(args[4])
        else: variant, world, cell, k0, k1 = args[0], args[1], None, int(args[2]), int(args[3])
        cert_chunk(ad, variant, world, cell, k0, k1)
    elif mode == "pilot":
        pilot(ad, int(args[0]), int(args[1]))
    else:
        raise SystemExit(f"unknown mode {mode}")
