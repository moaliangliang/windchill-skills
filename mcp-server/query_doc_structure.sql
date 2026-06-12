-- ============================================================
-- 文档 Q/FTD.0F-GY/YZ00025 的所有大小版本及下层文档
-- ============================================================

-- ============================================================
-- 第1部分：所有大小版本（含历史版本）
-- ============================================================
SELECT
    dm.WTDOCUMENTNUMBER       AS 文档编号,
    dm.NAME                   AS 文档名称,
    d.VERSIONIDA2VERSIONINFO  AS 大版本,
    d.ITERATIONIDA2ITERATIONINFO AS 小版本,
    d.STATESTATE              AS 状态,
    d.LATESTITERATIONINFO     AS 是否最新,
    d.CREATESTAMPA2           AS 创建时间,
    d.MODIFYSTAMPA2           AS 修改时间
FROM
    WTDOCUMENTMASTER dm
    JOIN WTDOCUMENT d ON d.IDA3MASTERREFERENCE = dm.IDA2A2
WHERE
    dm.WTDOCUMENTNUMBER = 'Q/FTD.0F-GY/YZ00025'
    AND dm.MARKFORDELETEA2 = 0
ORDER BY
    d.VERSIONLEVELA2VERSIONINFO DESC,
    d.IDA2A2 DESC;


-- ============================================================
-- 第2部分：最新版本的下层文档（子文档）
-- ============================================================
WITH DOC AS (
    SELECT d.IDA2A2
    FROM WTDOCUMENTMASTER dm
    JOIN WTDOCUMENT d ON d.IDA3MASTERREFERENCE = dm.IDA2A2 AND d.LATESTITERATIONINFO = 1
    WHERE dm.WTDOCUMENTNUMBER = 'Q/FTD.0F-GY/YZ00025'
      AND dm.MARKFORDELETEA2 = 0
)
SELECT
    l.STRUCTUREORDER       AS 序号,
    dm_child.WTDOCUMENTNUMBER AS 子文档编号,
    dm_child.NAME             AS 子文档名称,
    d_child.VERSIONIDA2VERSIONINFO AS 子文档大版本,
    d_child.ITERATIONIDA2ITERATIONINFO AS 子文档小版本,
    d_child.STATESTATE       AS 子文档状态,
    d_child.CREATESTAMPA2    AS 创建时间
FROM DOC
JOIN WTDOCUMENTUSAGELINK l ON l.IDA3A5 = DOC.IDA2A2 AND l.MARKFORDELETEA2 = 0
JOIN WTDOCUMENT d_child ON d_child.IDA2A2 = l.IDA3B5 AND d_child.MARKFORDELETEA2 = 0
JOIN WTDOCUMENTMASTER dm_child ON dm_child.IDA2A2 = d_child.IDA3MASTERREFERENCE
ORDER BY l.STRUCTUREORDER NULLS LAST, dm_child.WTDOCUMENTNUMBER;


-- ============================================================
-- 第3部分（可选）：下层文档的完整迭代历史
-- ============================================================
-- 把上面查到的子文档编号代入下面的 :child_doc_number
--
-- SELECT dm.WTDOCUMENTNUMBER AS 文档编号, dm.NAME AS 文档名称,
--        d.VERSIONIDA2VERSIONINFO AS 大版本,
--        d.ITERATIONIDA2ITERATIONINFO AS 小版本,
--        d.STATESTATE AS 状态, d.LATESTITERATIONINFO AS 是否最新,
--        d.MODIFYSTAMPA2 AS 修改时间
-- FROM WTDOCUMENTMASTER dm
-- JOIN WTDOCUMENT d ON d.IDA3MASTERREFERENCE = dm.IDA2A2
-- WHERE dm.WTDOCUMENTNUMBER = :child_doc_number
--   AND dm.MARKFORDELETEA2 = 0
-- ORDER BY d.VERSIONLEVELA2VERSIONINFO DESC, d.IDA2A2 DESC;
