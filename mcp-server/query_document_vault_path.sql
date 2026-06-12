-- ============================================================
-- 查询文档主内容存放的电子仓库路径
-- 通过文档编号 (WTDOCUMENTNUMBER) 查找文件存储位置
--
-- 使用说明:
--   1. 将 'DCN000001' 替换为实际的文档编号
--   2. 在 Windchill 数据库中执行（Oracle 或 SQL Server）
--   3. 返回路径为: <FVMOUNT.PATH>/<FVFOLDER层级>/<文件名>
--
-- 依赖表:
--   WTDOCUMENTMASTER    - 文档主数据（含编号）
--   WTDOCUMENT          - 文档迭代版本
--   HOLDERTOCONTENT     - 文档↔内容关联
--   APPLICATIONDATA     - 内容元数据（文件名、大小等）
--   FVFOLDER            - 文件库文件夹
--   FVMOUNT             - 文件库挂载点（含物理路径）
-- ============================================================

-- 方案A：通过 HOLDERTOCONTENT 关联（推荐，覆盖最常见的文档内容关联方式）
SELECT
    dm.WTDOCUMENTNUMBER        AS 文档编号,
    dm.NAME                    AS 文档名称,
    d.VERSIONIDA2VERSIONINFO   AS 版本,
    ad.FILENAME                AS 文件名,
    ad.FILESIZE                AS 文件大小_字节,
    ad.ROLE                    AS 内容角色,
    fv.NAME                    AS 电子仓库名称,
    fm.PATH                    AS 挂载点路径,
    ff.NAME                    AS 文件夹名称,
    -- 构造完整路径（Windchill 实际路径为 mount + 内部目录结构 + content_id + filename）
    fm.PATH || '/' || ff.NAME || '/' || ad.FILENAME AS 预估完整路径
FROM
    WTDOCUMENTMASTER dm
    JOIN WTDOCUMENT d
        ON d.IDA3MASTERREFERENCE = dm.IDA2A2
        AND d.LATESTITERATIONINFO = 1          -- 取最新版本
    -- 通过 HOLDERTOCONTENT 关联文档到其内容
    JOIN HOLDERTOCONTENT htc
        ON htc.IDA3A5 = d.IDA2A2              -- IDA3A5 为持有者(文档)引用
    JOIN APPLICATIONDATA ad
        ON ad.IDA2A2 = htc.IDA3B5             -- IDA3B5 为内容对象引用
        AND ad.ROLE = 'primary'               -- 主内容（primary）/ 附件（secondary）
    -- 内容 → 文件夹 → 挂载点 → 仓库
    LEFT JOIN FVFOLDER ff
        ON ff.IDA2A2 = ad.IDA3A4
    LEFT JOIN FVMOUNT fm
        ON fm.IDA2A2 = NVL(ff.IDA3A5, ff.IDA3B5)
    LEFT JOIN FVVAULT fv
        ON fv.IDA2A2 = fm.IDA3B5
WHERE
    dm.WTDOCUMENTNUMBER = 'DCN000001'        -- ← 替换为实际文档编号
    AND dm.MARKFORDELETEA2 = 0               -- 未删除
ORDER BY
    d.VERSIONLEVELA2VERSIONINFO DESC;


-- 方案B：宽泛搜索，不限定角色，可查所有关联文件
SELECT
    dm.WTDOCUMENTNUMBER  AS 文档编号,
    dm.NAME              AS 文档名称,
    d.VERSIONIDA2VERSIONINFO AS 版本,
    ad.FILENAME          AS 文件名,
    ad.FILESIZE          AS 文件大小_字节,
    ad.ROLE              AS 内容角色,
    ad.STREAMID          AS 流_ID,
    fm.PATH              AS 挂载点路径,
    fv.NAME              AS 电子仓库名称
FROM
    WTDOCUMENTMASTER dm
    JOIN WTDOCUMENT d
        ON d.IDA3MASTERREFERENCE = dm.IDA2A2
        AND d.LATESTITERATIONINFO = 1
    JOIN HOLDERTOCONTENT htc
        ON htc.IDA3A5 = d.IDA2A2
    JOIN APPLICATIONDATA ad
        ON ad.IDA2A2 = htc.IDA3B5
    LEFT JOIN FVFOLDER ff
        ON ff.IDA2A2 = ad.IDA3A4
    LEFT JOIN FVMOUNT fm
        ON fm.IDA2A2 = NVL(ff.IDA3A5, ff.IDA3B5)
    LEFT JOIN FVVAULT fv
        ON fv.IDA2A2 = fm.IDA3B5
WHERE
    dm.WTDOCUMENTNUMBER = 'DCN000001'
    AND dm.MARKFORDELETEA2 = 0
ORDER BY
    ad.ROLE NULLS LAST,
    ad.FILENAME;


-- 方案C：EPMDocument (CAD 图纸) 的内容查询
-- CAD 文档的内容模型不同，使用 EPMDOCUMENT 直接存储
SELECT
    em.DOCUMENTNUMBER        AS CAD文档编号,
    em.NAME                  AS CAD文档名称,
    ed.VERSIONIDA2VERSIONINFO AS 版本,
    ad.FILENAME              AS 文件名,
    ad.FILESIZE              AS 文件大小_字节,
    fm.PATH                  AS 挂载点路径
FROM
    EPMDOCUMENTMASTER em
    JOIN EPMDOCUMENT ed
        ON ed.IDA3MASTERREFERENCE = em.IDA2A2
        AND ed.LATESTITERATIONINFO = 1
    JOIN HOLDERTOCONTENT htc
        ON htc.IDA3A5 = ed.IDA2A2
    JOIN APPLICATIONDATA ad
        ON ad.IDA2A2 = htc.IDA3B5
        AND ad.ROLE = 'primary'
    LEFT JOIN FVFOLDER ff
        ON ff.IDA2A2 = ad.IDA3A4
    LEFT JOIN FVMOUNT fm
        ON fm.IDA2A2 = NVL(ff.IDA3A5, ff.IDA3B5)
WHERE
    em.DOCUMENTNUMBER = 'CAD000001'
    AND em.MARKFORDELETEA2 = 0
ORDER BY
    ed.VERSIONLEVELA2VERSIONINFO DESC;
