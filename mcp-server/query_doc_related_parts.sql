-- ============================================================
-- 根据文档编号查询关联物料
-- 文档与物料的关联通过三种链接表：
--   1. WTPARTDESCRIBELINK       → 描述链接（文档描述物料）
--   2. WTPARTREFERENCELINK      → 参考链接（文档参考物料）
--   3. MPMWTPARTTOEPMDOCUMENTLINK → CAD图纸与物料关联
--
-- 使用说明:
--   将 'DCN000001' 替换为实际文档编号
-- ============================================================


-- ============================================================
-- 第〇步：诊断 — 先确认文档是否存在、是什么类型
-- ============================================================
-- 在 WTDocument 中查找
SELECT 'WTDocument' AS 文档类型, IDA2A2, WTDOCUMENTNUMBER AS 文档编号, NAME, LATESTITERATIONINFO
FROM WTDOCUMENTMASTER
WHERE WTDOCUMENTNUMBER = 'DCN000001';        -- ← 替换

-- 在 EPMDocument 中查找
SELECT 'EPMDocument' AS 文档类型, IDA2A2, DOCUMENTNUMBER AS 文档编号, NAME
FROM EPMDOCUMENTMASTER
WHERE DOCUMENTNUMBER = 'DCN000001';           -- ← 替换

-- 确认链接表中是否有记录
-- 把上面查到的 IDA2A2 代入下面的 :doc_oid
-- SELECT COUNT(*) FROM WTPARTDESCRIBELINK WHERE IDA3B5 = :doc_oid AND MARKFORDELETEA2 = 0;
-- SELECT COUNT(*) FROM WTPARTREFERENCELINK WHERE IDA3B5 = :doc_oid AND MARKFORDELETEA2 = 0;


-- ============================================================
-- 方案A（推荐）：查 WTDocument 关联的物料
-- ============================================================
WITH DOC AS (
    -- 取文档最新版本
    SELECT d.IDA2A2, dm.WTDOCUMENTNUMBER, dm.NAME AS DOCNAME,
           d.VERSIONIDA2VERSIONINFO AS DOCVERSION, d.STATESTATE AS DOCSTATE
    FROM WTDOCUMENTMASTER dm
    JOIN WTDOCUMENT d ON d.IDA3MASTERREFERENCE = dm.IDA2A2 AND d.LATESTITERATIONINFO = 1
    WHERE dm.WTDOCUMENTNUMBER = 'DCN000001'     -- ← 替换为实际文档编号
      AND dm.MARKFORDELETEA2 = 0
),
DESCRIBE_PARTS AS (
    SELECT '描述物料' AS 关联类型, l.IDA3A5 AS part_oid
    FROM DOC, WTPARTDESCRIBELINK l
    WHERE l.IDA3B5 = DOC.IDA2A2 AND l.MARKFORDELETEA2 = 0
),
REFERENCE_PARTS AS (
    SELECT '参考物料' AS 关联类型, l.IDA3A5 AS part_oid
    FROM DOC, WTPARTREFERENCELINK l
    WHERE l.IDA3B5 = DOC.IDA2A2 AND l.MARKFORDELETEA2 = 0
)
SELECT
    DOC.WTDOCUMENTNUMBER  AS 文档编号,
    DOC.DOCNAME           AS 文档名称,
    DOC.DOCVERSION        AS 文档版本,
    DOC.DOCSTATE          AS 文档状态,
    dl.关联类型,
    pm.WTPARTNUMBER       AS 物料编号,
    pm.NAME               AS 物料名称,
    p.VERSIONIDA2VERSIONINFO AS 物料版本,
    p.STATESTATE          AS 物料状态
FROM DOC
JOIN (
    SELECT 关联类型, part_oid FROM DESCRIBE_PARTS
    UNION ALL
    SELECT 关联类型, part_oid FROM REFERENCE_PARTS
) dl ON 1=1
JOIN WTPART p ON p.IDA2A2 = dl.part_oid AND p.LATESTITERATIONINFO = 1 AND p.MARKFORDELETEA2 = 0
JOIN WTPARTMASTER pm ON pm.IDA2A2 = p.IDA3MASTERREFERENCE
ORDER BY dl.关联类型, pm.WTPARTNUMBER;


-- ============================================================
-- 方案B：根据 CAD 文档（EPMDocument）编号查关联物料
-- ============================================================
WITH DOC AS (
    SELECT ed.IDA2A2, em.DOCUMENTNUMBER, em.NAME AS DOCNAME,
           ed.VERSIONIDA2VERSIONINFO AS DOCVERSION, ed.STATESTATE AS DOCSTATE
    FROM EPMDOCUMENTMASTER em
    JOIN EPMDOCUMENT ed ON ed.IDA3MASTERREFERENCE = em.IDA2A2 AND ed.LATESTITERATIONINFO = 1
    WHERE em.DOCUMENTNUMBER = 'CAD000001'       -- ← 替换为实际 CAD 文档编号
      AND em.MARKFORDELETEA2 = 0
)
SELECT
    DOC.DOCUMENTNUMBER    AS CAD文档编号,
    DOC.DOCNAME           AS CAD文档名称,
    DOC.DOCVERSION        AS CAD版本,
    'CAD关联物料'         AS 关联类型,
    pm.WTPARTNUMBER       AS 物料编号,
    pm.NAME               AS 物料名称,
    p.VERSIONIDA2VERSIONINFO AS 物料版本,
    p.STATESTATE          AS 物料状态
FROM DOC
JOIN MPMWTPARTTOEPMDOCUMENTLINK l
    ON l.IDA3B5 = DOC.IDA2A2 AND l.MARKFORDELETEA2 = 0
JOIN WTPART p ON p.IDA2A2 = l.IDA3A5 AND p.LATESTITERATIONINFO = 1 AND p.MARKFORDELETEA2 = 0
JOIN WTPARTMASTER pm ON pm.IDA2A2 = p.IDA3MASTERREFERENCE
ORDER BY pm.WTPARTNUMBER;


-- ============================================================
-- 方案C：简易版 — 先确认文档是否存在再查关联
-- ============================================================
-- 第1步：查文档是否存在
-- ============================================================
SELECT 'WTDocument' AS TABLE_NAME, IDA2A2, WTDOCUMENTNUMBER, NAME, CREATESTAMPA2
FROM WTDOCUMENTMASTER
WHERE WTDOCUMENTNUMBER = 'DCN000001'
UNION ALL
SELECT 'EPMDocument', IDA2A2, DOCUMENTNUMBER, NAME, CREATESTAMPA2
FROM EPMDOCUMENTMASTER
WHERE DOCUMENTNUMBER = 'DCN000001';

-- 把上面查到的 IDA2A2 值代入下面的 :master_oid
--
-- 第2步：查最新迭代
-- ============================================================
-- SELECT IDA2A2, VERSIONIDA2VERSIONINFO, STATESTATE, LATESTITERATIONINFO
-- FROM WTDOCUMENT
-- WHERE IDA3MASTERREFERENCE = :master_oid AND MARKFORDELETEA2 = 0
-- ORDER BY VERSIONLEVELA2VERSIONINFO DESC;
--
-- 第3步：查链接表
-- ============================================================
-- SELECT 'DESCRIBE' AS LINK_TYPE, IDA3A5 AS PART_OID FROM WTPARTDESCRIBELINK
-- WHERE IDA3B5 = :doc_iter_oid AND MARKFORDELETEA2 = 0
-- UNION ALL
-- SELECT 'REFERENCE', IDA3A5 FROM WTPARTREFERENCELINK
-- WHERE IDA3B5 = :doc_iter_oid AND MARKFORDELETEA2 = 0;
--
-- 第4步：查物料信息
-- ============================================================
-- SELECT pm.WTPARTNUMBER, pm.NAME, p.VERSIONIDA2VERSIONINFO, p.STATESTATE
-- FROM WTPART p
-- JOIN WTPARTMASTER pm ON pm.IDA2A2 = p.IDA3MASTERREFERENCE
-- WHERE p.IDA2A2 = :part_oid AND p.LATESTITERATIONINFO = 1;
