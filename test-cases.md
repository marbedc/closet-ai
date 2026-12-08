# ClosetAI — Stylist Agent Testing and Evaluation

## 1. Objectives and environment

Evaluate outfit completeness, wardrobe grounding, occasion suitability, color and pattern coordination, preference handling, accessories, repeatability, and frontend rendering.

- Branch: `feature/stylist-testing`; initial integrated commit: `94a3096`.
- Technologies: FastAPI, Gemini, LangGraph.
- Interfaces: Swagger (`http://127.0.0.1:8000/docs`) and React frontend.
- Endpoint: `POST /stylist/recommend`.
- Testing period: December 5–6, 2026 (local time).
- Requested test user: `user_id=1`; ownership is not independently verified.

**Evaluation rubric:** A valid outfit contains a top and bottom or a dress, with suitable shoes when available. Outerwear and accessories complement the outfit when appropriate. Colors, patterns and occasion tags should be compatible. Preferred colors should be used when suitable; otherwise the agent should explain the fallback. Returned IDs must exist in the active wardrobe, with no duplicates. Occasion tags serve as a proxy for formality. Pass means the observed result meets the stated criterion; Pass with observation means a limitation remains; Pending means evidence is insufficient or the test is unexecuted.

## 2. Test wardrobe

| Phase | Size | Purpose |
|---|---:|---|
| Initial | 12 | Standard recommendations, ID checks and incomplete wardrobes |
| Expanded | 16 | Same-color items with different occasion tags |
| Final | 50 | Broader outfit selection, accessories, repeatability and frontend preferences |

The initial 12 records had unique IDs and populated metadata (TC-01: Pass for retrieval). The restored 16-item listing also had distinct IDs. The frontend showed 50 items after adding 34 items. The supplied final wardrobe listing contains 50 records with 50 distinct IDs. Image-level accuracy and ownership remain unverified. Historical and restored IDs are preserved in Appendix A. IDs changed when items were deleted and reuploaded.

### Final wardrobe composition

| Category | Items | Examples |
|---|---:|---|
| Tops | 13 | T-shirts, blouses, sweaters, exercise tops |
| Bottoms | 11 | Jeans, trousers, skirt, leggings, shorts |
| Dresses | 6 | Casual, work and evening dresses |
| Outerwear | 5 | Blazers, trench coat, denim jacket, hoodie |
| Shoes | 9 | Sneakers, flats, heels, boots, sandals, slippers |
| Accessories | 6 | Handbag, clutch, scarf, necklace, belt, gym bag |
| **Total** | **50** | |

All 50 records have distinct IDs and populated category, color, pattern and occasion fields. The complete inventory is in Appendix A. Categories and occasion labels reflect stored metadata, not an independent image-classification audit.

## 3. Initial recommendations and regression testing

| Test | Occasion | Initial result (12 items) | Outcome |
|---|---|---|---|
| TC-02 / QUAL-01 | Casual | W11 striped top, W02 blue bottoms, W05 white shoes | Pass |
| TC-03 / QUAL-02 | Class | Same items as Casual; explanation adapted to class | Pass |
| TC-04 / QUAL-03 | Interview | W07 white top, W06 black bottoms, W12 black outerwear, W08 black shoes | Pass on metadata |
| TC-05 / QUAL-04 | Party | W10 black dress only, despite available shoes | Initial fail; passed after fix |

All 11 returned ID occurrences (8 distinct IDs) matched the initial listing. Class returned HTTP 200; other HTTP statuses were not recorded. The initial party failure was one underlying issue, not two independent failures. The interview layering was initially assessed from metadata only.

### Shoe-selection regression

The prompt was changed to include suitable shoes when available, without forcing unsuitable shoes. The validator was unchanged at this stage.

| Scenario | Observed result | Outcome |
|---|---|---|
| Party, full wardrobe | Black dress + black Work shoes | Pass |
| Party, black shoes removed | Black dress + white Everyday shoes | Pass with observation: suitability uncertain |
| Party, no shoes | Black dress only | Pass |
| Casual, no shoes | Striped top + blue bottoms | Pass |
| Party, only unsuitable shoes | Black dress only | Pass, conditional on reported fixture |

Five post-change scenarios met the revised rubric, with the qualifications above. Missing-shoe explanations were not explicit. These were single runs, not a repeatability study.

## 4. Empty and incomplete wardrobe tests

| Test | Setup / request | Observed result | Outcome |
|---|---|---|---|
| EDGE-01 | Empty / Casual | Empty outfits; asks user to upload clothing | Pass |
| EDGE-02 | No formal dress / Party | Red top, black pants and black shoes | Pass with observation: fallback not explained |
| EDGE-03 | No shoes / Party and Casual | Valid core outfits without shoes | Pass (see Section 3) |
| EDGE-04 | Only tops / Class | Empty outfits; asks for top and bottom or dress | Pass |
| EDGE-05 | Single formal dress / Party | Dress alone, no invented shoes | Pass |
| EDGE-06 | Formal dress and Work shoes / Sports | Initially recommended dress and shoes; after fix returned empty outfits and clarification | Initial fail; retest pass |
| EDGE-07 | Same fixture / Sleep | Dress only, described as sleep alternative | Pass with observation: comfort not established |

A second prompt improvement removed the requirement to always generate an outfit. It now permits an appropriate alternative or a clarification when no suitable outfit exists. Party regression on the same fixture was reported successful (raw response not supplied). The original Interview variant of EDGE-02 and single-T-shirt variant of EDGE-05 remain undocumented. Fixture contents for several deletion tests were reported rather than independently exported.

## 5. Preference and occasion tests — 16 items

| Test | Request | Actual selection | Outcome |
|---|---|---|---|
| QUAL-05 | Interview, no preference | W07, W06, W08; repeated selection reported | Pass; limited diversity |
| QUAL-06 | Interview, prefer beige | W07, W09, W08 | Pass |
| QUAL-07 | Interview, avoid black | W07, W09, W05 | Pass with observation: Everyday shoes |
| QUAL-08 | Interview, prefer and avoid black | No response recorded | Pending |
| QUAL-09 | Interview, prefer beige (2 runs) | W13, W15, W08; W12 added in one run | Pass (2/2) |
| QUAL-10 | Exercise, prefer beige | W16, W14, W05 | Pass with observation: workout suitability of shoes unverified |

QUAL-09 and QUAL-10 selected the correct occasion-specific beige garments and excluded the competing Work or Exercise garments. All 10 returned ID occurrences across these three requests matched the 16-item listing. The results support occasion-sensitive selection rather than color matching alone.

## 6. Expanded wardrobe testing — 50 items

### 6.1 Repeated backend requests (before accessory improvement)

| Occasion | Runs | Observed selections | Suitability | Distinct outfits |
|---|---:|---|---|---:|
| Casual | 3 | Striped blue/white top, blue jeans, white sneakers | 3/3 pass | 1 |
| Class | 3 | Same core outfit as Casual | 3/3 pass | 1 |
| Interview | 3 | White top/black bottoms/black shoes; beige top/bottoms/black shoes, with or without beige outerwear | 3/3 pass | 3 |

All nine supplied responses returned an outfit without clarification. No duplicate IDs appeared within an outfit. There were four distinct item sets across these nine requests (Casual and Class shared one). Across the three occasions, suitability was 9/9 by reported metadata and explanations; all 28 returned ID occurrences match the supplied 50-item listing. Casual and Class showed strong consistency but limited diversity.

### 6.2 Accessory recommendation improvement

**Finding:** The wardrobe supported Accessories, but the stylist role mapping and prompt did not explicitly include them. The validator's one-per-category loop also omitted Accessories. Accessory support was therefore incomplete in the inspected code.

**Improvement:** Accessory-aware recommendation behavior was introduced and retested. The intended implementation is to map Accessories to `accessory`, guide the model to select suitable accessories, and enforce the category limit if one accessory per outfit is intended. The final source diff was not supplied for independent verification.

| Retest | Actual result | Outcome |
|---|---|---|
| Casual backend, 3 runs | Same striped top, jeans and white shoes plus black accessory (belt) | 3/3 pass for accessory inclusion |
| Party frontend | Emerald dress, black heels, gold clutch | Pass |
| Class frontend | Blue sweater, jeans, white sneakers, black belt in one run; no accessory in another | Pass for rendering; accessory inclusion varies |
| Exercise frontend | Purple top, navy leggings, pink sneakers; purple gym bag in a later run | Pass |
| Interview frontend | White shirt, black skirt and black flats, with or without beige coat; no accessory in these runs | Pass for core outfit |

The frontend successfully renders accessory images, labels and metadata when returned. Accessories are treated as optional when appropriate; universal inclusion has not been established. If the product requires an accessory whenever suitable, additional tests are needed for omitted accessories.

### 6.3 Frontend color preference evaluation

| Test | Occasion / preferred color | Observed outfit | Outcome |
|---|---|---|---|
| PREF-01 | Casual / pink | Pink dress, white sneakers, black belt | Pass |
| PREF-02 | Interview / beige | Beige blouse, pants, coat, heels and floral scarf | Pass |
| PREF-03 | Party / red | Red dress and heels, gold clutch | Pass |
| PREF-04 | Exercise / purple* | Purple top and gym bag, navy leggings, pink sneakers | Pass for observed outfit |
| PREF-05 | Formal Event / green | Emerald dress, beige heels, gold clutch | Pass |
| PREF-06 | Class / yellow | Yellow sweater, jeans, white sneakers, black belt | Pass |

*The Exercise screenshot does not show the input field; purple preference submission is not independently confirmed. Five visible preference inputs were satisfied (5/5); the Exercise outfit is appropriate and contains purple but is excluded from that denominator. The beige heels were tagged Formal, but are a reasonable interview alternative. The screenshots demonstrate successful rendering of three-, four- and five-item outfits, with explanations consistent with displayed items.

### 6.4 Unavailable or unsuitable preferred colors

| Request | Before improvement | After improvement | Outcome |
|---|---|---|---|
| Interview / purple | Professional white/beige/black outfit; no reason for omitting purple | White shirt, black trousers and flats; explains purple tops were exercise clothing | Pass after fix |
| Casual / orange | Yellow sweater, jeans, white sneakers; no reason for omitting orange | Same core outfit; explains orange unavailable and yellow selected as alternative | Pass after fix |

The prompt was updated to explain unmet color preferences rather than silently ignoring them. Appropriate alternatives were observed in both tests before and after the change (2/2). Explicit fallback explanations improved from 0/2 to 2/2. The final listing confirms no orange items and no purple Work items; purple items are tagged Exercise. The orange explanation exceeded the original 1–2 sentence guideline, and the purple explanation omitted the shoes from its description; neither undermines the fallback result, but both are minor explanation-quality observations.

## 7. ID validation, user ownership and integration

| Test | Finding | Status |
|---|---|---|
| ID-01 | Initial standard responses: 11/11 ID occurrences found; QUAL-09/10: 10/10 found | Pass for checked ID membership only |
| ID-02 | Controlled nonexistent-ID output | Pending |
| ID-03 | User 999 returned the same items as user 1; retrieval uses default local user | Fail: requested-user isolation; assigned to J.J. |
| ID-04 | Controlled foreign-user ID output / separate two-user fixture | Pending |
| FE-01 | Occasion selector, generation, item cards, images and explanations observed across six occasions | Pass for observed rendering |
| FE-02 | Preferred-color input and fallback explanations rendered | Pass for observed cases |
| FE-03 | Accessory cards and role labels rendered | Pass |
| FE-04 | Save outfit persistence | Pending; button appears disabled in supplied screenshots |

The inspected `validate_outfit_items` rejects unknown and duplicate IDs, duplicate core categories, and invalid core combinations. Code inspection is not a substitute for executing negative tests. The inspected retrieval path does not accept a requested user ID and uses `_local_user_id()`; a controlled two-user test is still needed after the fix. Successful UI rendering does not prove ownership isolation or saved-outfit persistence.

## 8. Findings, improvements and conclusion

| Finding | Improvement | Retest evidence |
|---|---|---|
| Suitable shoes omitted | Require suitable shoes when available | Five shoe scenarios met revised rubric, with observations |
| Unsuitable sports outfit | Allow clarification instead of forcing an outfit | Sports failure corrected on retest |
| Accessories omitted | Introduce accessory-aware selection and role support | 3/3 Casual backend runs included accessory; frontend examples confirmed |
| Color preference silently ignored | Explain unavailable or unsuitable colors | 2/2 fallback explanations after fix |
| Repeated outfits | Identified as diversity limitation | Casual and Class each returned one distinct outfit across three runs |
| User isolation | Assigned retrieval issue to J.J. | Unresolved in available evidence |

**Conclusion:** Manual testing across progressively larger wardrobes (12, 16 and 50 items) identified concrete weaknesses and supported targeted improvements to recommendation completeness, contextual suitability, accessory handling and transparency. The final frontend examples show coordinated outfits for Casual, Class, Interview, Party, Exercise and Formal Event. The agent also demonstrated the ability to prioritize occasion suitability over unavailable or unsuitable color preferences.

The evidence supports functional improvement on the tested scenarios, not a universal accuracy or reliability claim. A single overall pass rate is intentionally omitted because several tests reuse responses, use different fixture sizes or rubrics, and include before/after runs. Scenario-specific counts above are more meaningful.

## Appendix A — Wardrobe ID reference

Historical 12-item fixture (December 5; not current IDs):

| Ref | Category | Color | Pattern | Occasion | Actual ID |
|---|---|---|---|---|---|
| W01 | Tops | red | solid | Everyday | `72aa42a9-ee7f-4a63-a8a4-2b4ba0d4e48f` |
| W02 | Bottoms | blue | solid | Everyday | `aa53b625-af8e-430e-8549-447e9176eb88` |
| W03 | Tops | blue | Other | Everyday | `76f654f1-20ab-4d85-b1a6-c6d1e4e871ca` |
| W04 | Tops | brown | Other | Everyday | `eb79a8ee-bf1d-43e2-8730-73a72124a369` |
| W05 | shoes | white | solid | Everyday | `99eb4fcd-053f-4ced-98b0-84c0fa667071` |
| W06 | Bottoms | black | solid | Work | `8494a5ef-a988-4e64-bf6e-919d481d4876` |
| W07 | Tops | white | solid | Work | `428c2312-7a94-481c-bf75-1b6faf8a5e50` |
| W08 | shoes | black | solid | Work | `008b0609-15fc-41d2-a4ab-81037452e31b` |
| W09 | Bottoms | beige | solid | Work | `8d202427-022c-48fe-9f37-84c82f3e5754` |
| W10 | Dresses | black | solid | formal | `8d9dcd4d-fa5c-4499-8503-9b4390d4ee25` |
| W11 | Tops | blue and white | striped | Everyday | `ce22fd44-444c-42d2-9b61-91e0f830ace6` |
| W12 | Outerwear | black | solid | Work | `d3605b21-957a-4c32-ba0e-64d024102808` |

Restored 16-item fixture (IDs used in later tests):

| Ref | Category | Color | Pattern | Occasion | ID |
|---|---|---|---|---|---|
| W01 | Tops | red | solid | Everyday | 31a26aad-db07-49bb-81b7-b7e168149bf3 |
| W02 | Bottoms | blue | solid | Everyday | 5e0cb64a-6a4a-4206-b14b-74b9e600aa18 |
| W03 | Tops | blue | Other | Everyday | 74c91714-c164-4f9f-9f12-a77c415cd66f |
| W04 | Tops | brown | Other | Everyday | 1066791f-7bdf-4f16-b2ec-a6448f50b0b2 |
| W05 | shoes | white | solid | Everyday | 4bb349db-c13b-4ad2-aa10-0e84682a0374 |
| W06 | Bottoms | black | solid | Work | bdad7629-399d-4803-8fc6-778d1ca9d103 |
| W07 | Tops | white | solid | Work | b42dd271-9163-4494-90d3-3c9cf9d9199e |
| W08 | shoes | black | solid | Work | 2ac420c8-a1ca-48e7-94a0-ccb0f6b84953 |
| W09 | Bottoms | beige | solid | Work | 3d578932-10a1-4de7-b63f-7c0760bea708 |
| W10 | Dresses | black | solid | formal | b0db10a3-064c-467e-ad63-b404d5ea5804 |
| W11 | Tops | blue and white | striped | Everyday | ff1ab9fb-bc87-4a97-82a4-338ac80d5966 |
| W12 | Outerwear | black | solid | Work | 8012665a-920b-4d5d-b7ef-4a7fc6c34279 |
| W13 | Tops | beige | solid | Work | ed4416f3-41ef-428b-80f2-5477d0ef78d5 |
| W14 | Bottoms | beige | solid | Exercise | 98024ec6-df69-4cec-83b3-2e06ed9cc11b |
| W15 | Bottoms | beige | solid | Work | b8890cc5-30b8-4870-8d13-fc6a778beb9b |
| W16 | Tops | beige | solid | Exercise | b952b240-069b-4780-a6b6-66bd22560cef |

Intermediate shoe reuploads: W05 `741ad30c-8997-4af4-966a-cc60c4b729de`; W08 `ba60cc57-81d2-4bb8-a279-3923a5d973aa`. Intermediate single black dress: `bd6a9cd0-8f4a-465c-8476-32cf41b59caf`. These are historical fixture IDs, not necessarily active now.

### Final 50-item inventory

Source: supplied 50-record wardrobe JSON listing. Item descriptions use filenames and earlier fixture descriptions; stored metadata is retained (capitalization normalized for readability).

| Ref | Clothing item | Category | Color | Pattern | Occasion | ID |
|---|---|---|---|---|---|---|
| W01 | Red T-shirt | Tops | red | solid | Everyday | `31a26aad-db07-49bb-81b7-b7e168149bf3` |
| W02 | Blue jeans | Bottoms | blue | solid | Everyday | `5e0cb64a-6a4a-4206-b14b-74b9e600aa18` |
| W03 | Blue patterned sweater | Tops | blue | Other | Everyday | `74c91714-c164-4f9f-9f12-a77c415cd66f` |
| W04 | Brown cardigan | Tops | brown | Other | Everyday | `1066791f-7bdf-4f16-b2ec-a6448f50b0b2` |
| W05 | White sneakers | Shoes | white | solid | Everyday | `4bb349db-c13b-4ad2-aa10-0e84682a0374` |
| W06 | Black pants | Bottoms | black | solid | Work | `bdad7629-399d-4803-8fc6-778d1ca9d103` |
| W07 | White shirt | Tops | white | solid | Work | `b42dd271-9163-4494-90d3-3c9cf9d9199e` |
| W08 | Black flats | Shoes | black | solid | Work | `2ac420c8-a1ca-48e7-94a0-ccb0f6b84953` |
| W09 | Beige pants | Bottoms | beige | solid | Work | `3d578932-10a1-4de7-b63f-7c0760bea708` |
| W10 | Black dress | Dresses | black | solid | Formal | `b0db10a3-064c-467e-ad63-b404d5ea5804` |
| W11 | Blue and white striped top | Tops | blue and white | striped | Everyday | `ff1ab9fb-bc87-4a97-82a4-338ac80d5966` |
| W12 | Black blazer | Outerwear | black | solid | Work | `8012665a-920b-4d5d-b7ef-4a7fc6c34279` |
| W13 | Beige blouse | Tops | beige | solid | Work | `ed4416f3-41ef-428b-80f2-5477d0ef78d5` |
| W14 | Beige exercise joggers | Bottoms | beige | solid | Exercise | `98024ec6-df69-4cec-83b3-2e06ed9cc11b` |
| W15 | Beige work pants | Bottoms | beige | solid | Work | `b8890cc5-30b8-4870-8d13-fc6a778beb9b` |
| W16 | Beige sports bra | Tops | beige | solid | Exercise | `b952b240-069b-4780-a6b6-66bd22560cef` |
| W17 | Pink floral blouse | Tops | pink | floral | Everyday | `58336f50-84a4-41b9-97bb-43c56278015a` |
| W18 | Black t shirt | Tops | black | solid | Exercise | `52c70b77-f6fc-4dc0-9a9c-a9188760b0b3` |
| W19 | Green satin blouse | Tops | green | solid | Work | `fc06cd43-d652-40b0-8363-15507dc363a4` |
| W20 | Yellow sweater | Tops | yellow | Other | Everyday | `3632ccdf-dffd-409c-bb96-303fd141517a` |
| W21 | Purple exercise top | Tops | purple | solid | Exercise | `b2712c2c-5260-459f-92e8-42c45467dc53` |
| W22 | Pajamas top | Tops | white and red | Other | Everyday | `1cfbfacb-c8ca-4381-abff-07fec9316eca` |
| W23 | White jeans | Bottoms | white | solid | Everyday | `3754ca83-d3ed-4b2b-8783-4e4f6f98a4a3` |
| W24 | Gray plaid trousers | Bottoms | gray | Other | Work | `0cac9d51-0124-45ea-bada-3c302132d16e` |
| W25 | Black pencil skirt | Bottoms | black | solid | Work | `1c6582a1-89da-45a4-a310-43814380b0d6` |
| W26 | Navy leggings | Bottoms | navy blue | solid | Exercise | `4f44adfc-bc7e-4e20-a934-312e99bb0332` |
| W27 | Denim shorts | Bottoms | light blue | solid | Everyday | `fecb8110-d6a1-4d27-828f-67e69ad04015` |
| W28 | Pajamas pants | Bottoms | pink | Other | Everyday | `09b7e11b-f039-44b6-aafc-52f34706fc9c` |
| W29 | Red cocktail dress | Dresses | red | solid | Formal | `29c8a62f-fce8-4dfc-9beb-5c2255a293f0` |
| W30 | Blue floral dress | Dresses | blue | floral | Everyday | `1e0863c6-feb6-4637-9b6c-79c8ab1d7b1d` |
| W31 | Navy work dress | Dresses | navy blue | solid | Work | `9c775e41-ac35-4160-bfad-813e5bbec919` |
| W32 | Green evening dress | Dresses | emerald green | solid | Formal | `7c3c6b5b-f457-4e7f-9f3d-17b8aab3cb40` |
| W33 | Pink casual dress | Dresses | pink | solid | Everyday | `a9c9361f-b4f8-489d-9799-759fb8b86739` |
| W34 | Denim jacket | Outerwear | light blue | solid | Everyday | `8b8eafeb-5b12-4ba2-b327-c35383e469ea` |
| W35 | Beige trench coat | Outerwear | beige | solid | Work | `ae0400c5-70bd-4723-a725-7913846880d5` |
| W36 | White blazer | Outerwear | white | solid | Work | `8800e620-9c9e-4842-993e-14dde01da6c4` |
| W37 | Gray sports hoodie | Outerwear | gray | solid | Exercise | `726d789b-84ae-4007-affa-f0ed79c32d1a` |
| W38 | Red heels | Shoes | red | solid | Formal | `8521e512-a5ea-46ac-b2e7-19cae0335337` |
| W39 | Beige heels | Shoes | beige | solid | Formal | `ce8751d4-89ad-42a2-a21a-12503cda312d` |
| W40 | Pink running shoes | Shoes | pink | solid | Exercise | `2a5e529b-a4d6-4e37-a9de-86c4b7fa74a3` |
| W41 | Brown ankle boots | Shoes | brown | solid | Everyday | `8f4b9e2f-b2dc-490b-9525-2a53f50f4911` |
| W42 | Tan sandals | Shoes | tan | solid | Everyday | `2bc30558-f4cd-4118-9603-1d561da8b425` |
| W43 | Black heels | Shoes | black | solid | Formal | `d27e33d7-459e-4033-a59a-a6888617a00a` |
| W44 | Gray slippers | Shoes | grey | solid | Everyday | `b19623e8-fc2f-4c82-afeb-5ecc4bad8855` |
| W45 | Black handbag | Accessories | black | Other | Everyday | `3bb2aece-a138-4c76-b30c-503c4dce1506` |
| W46 | Gold clutch | Accessories | gold | solid | Formal | `6d569a6c-2b43-4717-8c16-ffd158a515f2` |
| W47 | Floral scarf | Accessories | beige | floral | Everyday | `f9bfdfed-16a7-4711-a82d-3631084afa5c` |
| W48 | Gold necklace | Accessories | gold | solid | Everyday | `5040b31f-fac4-45ee-a6b2-463f05e837b4` |
| W49 | Black belt | Accessories | black | solid | Everyday | `73af74bb-c21e-40ac-a7d9-08a3b8fa56be` |
| W50 | Purple gym bag | Accessories | purple | solid | Exercise | `a7f281ca-4b08-4573-9c94-b8c9f61b480c` |

## Appendix B — Reproduction and evidence

Example request (change occasion and preferences for each scenario):

```json
{"user_id":1,"occasion":"Interview","preferences":{"preferred_colors":["beige"],"avoid_colors":[]}}
```

For future runs, record fixture size, active wardrobe export, request, response, HTTP status, commit, and screenshot or log path. Keep raw JSON and screenshots separately when available rather than repeating them in this report. Historical raw responses remain in the original test document; this consolidated report retains their substantive results. No screenshot paths or unrecorded HTTP statuses have been invented.
