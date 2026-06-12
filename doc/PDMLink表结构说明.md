
## 一、Part 管理

Part 是 PDMLink 中最核心的业务对象，对应现实世界中的物料或零件。所有 BOM 结构、变更管理、CAD 关联都围绕 Part 展开。Part 在数据库中以 **Master—Iteration** 双层模式存储，理解这一模式是掌握 Windchill 数据结构的关键。

### 1. WTPART — Part 迭代实例表

对应 Java 类：`wt.part.WTPart`

存储 Part 的每一个迭代版本数据（如 A.1、A.2、B.1……）。Part 的版本化属性（生命周期状态、版本号、检出状态等）均存储在此表。

| 列名                           | 类型            | 空值       | 说明                                                                   |
| ---------------------------- | ------------- | -------- | -------------------------------------------------------------------- |
| **IDA2A2**                   | NUMBER(22)    | NOT NULL | **[共有] 主键 PK**                                                       |
| IDA3MASTERREFERENCE          | NUMBER(22)    | Y        | **[共有] 所属 Master** → `WTPARTMASTER.IDA2A2`，同一 Part 的不同版本共享同一个 Master |
| IDA3CONTAINERREFERENCE       | NUMBER(22)    | Y        | **[共有] 容器引用** → 所属产品库/对象库                                            |
| IDA3DOMAINREF                | NUMBER(22)    | Y        | **[共有] 域引用** → 访问控制域                                                 |
| IDA3A2OWNERSHIP              | NUMBER(22)    | Y        | **[共有] 所有者引用**                                                       |
| IDA3A2STATE                  | NUMBER(22)    | Y        | **[共有] 生命周期状态引用**                                                    |
| IDA3VIEW                     | NUMBER(22)    | Y        | **视图引用**（设计/制造等）                                                     |
| IDA3A2LOCK                   | NUMBER(22)    | Y        | **[共有] 锁定引用**                                                        |
| IDA3A2FOLDERINGINFO          | NUMBER(22)    | Y        | **[共有] 文件夹引用**                                                       |
| IDA3B2FOLDERINGINFO          | NUMBER(22)    | Y        | **[共有] 额外文件夹引用**                                                     |
| IDA3TEAMID                   | NUMBER(22)    | Y        | **团队引用**                                                             |
| IDA3TEAMTEMPLATEID           | NUMBER(22)    | Y        | **团队模板引用**                                                           |
| IDA3D2ITERATIONINFO          | NUMBER(22)    | Y        | **[共有] 分支来源引用**                                                      |
| IDA3E2ITERATIONINFO          | NUMBER(22)    | Y        | **[共有] 分支目标引用**                                                      |
| IDA3B2ITERATIONINFO          | NUMBER(22)    | Y        | **[共有] 检出引用** — 非空表示被检出                                              |
| IDA3C2ITERATIONINFO          | NUMBER(22)    | Y        | **[共有] 前次迭代引用**                                                      |
| IDA2TYPEDEFINITIONREFERENCE  | NUMBER(22)    | Y        | **[共有] 子类型定义引用**                                                     |
| LATESTITERATIONINFO          | NUMBER(1)     | Y        | **[共有] 最新迭代标志**（1=最新，0=历史）                                           |
| ITERATIONIDA2ITERATIONINFO   | VARCHAR2(180) | Y        | **[共有] 迭代标识**（如 A.2 中的 "2"）                                          |
| VERSIONIDA2VERSIONINFO       | VARCHAR2(180) | Y        | **[共有] 版本标识**（如 "A"）                                                 |
| VERSIONLEVELA2VERSIONINFO    | NUMBER(22)    | Y        | **[共有] 版本级别编号**                                                      |
| VERSIONSORTIDA2VERSIONINFO   | VARCHAR2(600) | Y        | **[共有] 版本排序标识**                                                      |
| STATEITERATIONINFO           | VARCHAR2(90)  | NOT NULL | **[共有] 生命周期状态值**（如 `RELEASED`、`INWORK`）                              |
| STATESTATE                   | VARCHAR2(600) | NOT NULL | **[共有] 状态名称**                                                        |
| PARTTYPE                     | VARCHAR2(90)  | NOT NULL | **Part 类型**（如 `wt.part.WTPart`）                                      |
| SOURCE                       | VARCHAR2(90)  | NOT NULL | **来源**（make/buy 等）                                                   |
| PHASE                        | VARCHAR2(96)  | Y        | **阶段**                                                               |
| BRANCHIDITERATIONINFO        | NUMBER(22)    | Y        | **分支 ID**                                                            |
| CHECKOUTINFOISNULL           | NUMBER(1)     | Y        | **检出状态是否为 Null**                                                     |
| STATECHECKOUTINFO            | VARCHAR2(90)  | NOT NULL | **检出状态**                                                             |
| HASHANGINGCHANGE             | NUMBER(1)     | NOT NULL | **是否有进行中变更**                                                         |
| HASPENDINGCHANGE             | NUMBER(1)     | NOT NULL | **是否有待定变更**                                                          |
| HASRESULTINGCHANGE           | NUMBER(1)     | Y        | **是否有结果变更**                                                          |
| HASVARIANCE                  | NUMBER(1)     | NOT NULL | **是否有差异**                                                            |
| ONEOFFVERSIONIDA2ONEOFFVERSI | VARCHAR2(180) | Y        | **一次性版本号**                                                           |
| VARIATION1                   | VARCHAR2(90)  | Y        | **变型 1**                                                             |
| VARIATION2                   | VARCHAR2(90)  | Y        | **变型 2**                                                             |
| CONTRACTNUMBER               | VARCHAR2(96)  | Y        | **合同号**                                                              |
| JOBAUTHORIZATIONNUMBER       | VARCHAR2(96)  | Y        | **作业授权号**                                                            |
| MINIMUMREQUIRED              | NUMBER(22)    | Y        | **最小数量**                                                             |
| MAXIMUMALLOWED               | NUMBER(22)    | Y        | **最大数量**                                                             |
| MARKFORDELETEA2              | NUMBER(22)    | NOT NULL | **[共有] 删除标记**（0=正常，非 0=已标记删除）                                        |
| CREATESTAMPA2                | DATE          | Y        | **[共有] 创建时间戳**                                                       |
| MODIFYSTAMPA2                | DATE          | Y        | **[共有] 修改时间戳**                                                       |
| UPDATECOUNTA2                | NUMBER(22)    | Y        | **[共有] 更新计数** — 乐观锁版本号                                               |
| UPDATESTAMPA2                | DATE          | Y        | **[共有] 更新时间戳**                                                       |

### 2. WTPARTMASTER — Part Master 表

对应 Java 类：`wt.part.WTPartMaster`

存储 Part 的全局唯一标识信息（编号、名称等不变属性）。一个 Master 对应多个迭代实例。

| 列名                        | 类型            | 空值       | 说明                                                   |
| ------------------------- | ------------- | -------- | ---------------------------------------------------- |
| **IDA2A2**                | NUMBER(22)    | NOT NULL | **[共有] 主键 PK**                                       |
| **WTPARTNUMBER**          | VARCHAR2(120) | NOT NULL | **物料号（零件编号）**                                        |
| **NAME**                  | VARCHAR2(180) | NOT NULL | **物料名称**                                             |
| IDA3ORGANIZATIONREFERENCE | NUMBER(22)    | Y        | **[共有] 组织引用**                                        |
| IDA3CONTAINERREFERENCE    | NUMBER(22)    | Y        | **[共有] 容器引用**                                        |
| COLLAPSIBLE               | NUMBER(1)     | Y        | **BOM 中是否可折叠**                                       |
| PHANTOM                   | NUMBER(1)     | NOT NULL | **虚拟件标志**（1=虚拟件），虚拟件为逻辑装配，不实际生产/采购，BOM 展开时被跳过，子件向上合并 |
| ENDITEM                   | NUMBER(1)     | NOT NULL | **是否最终产品**                                           |
| HIDEPARTINSTRUCTURE       | NUMBER(1)     | NOT NULL | **结构树中隐藏**                                           |
| GENERICTYPE               | VARCHAR2(600) | NOT NULL | **[共有] 类属类型**                                        |
| SERIES                    | VARCHAR2(600) | Y        | **系列**                                               |
| DEFAULTTRACECODE          | VARCHAR2(3)   | NOT NULL | **默认跟踪码**                                            |
| DEFAULTUNIT               | VARCHAR2(90)  | NOT NULL | **默认单位**                                             |
| EFFPROPAGATIONSTOP        | NUMBER(1)     | Y        | **有效性传播停止**                                          |
| EFFCALCULATIONSTATUS      | VARCHAR2(600) | Y        | **有效性计算状态**                                          |
| SERVICEABLE               | NUMBER(1)     | Y        | **可维修**                                              |
| SERVICEKIT                | NUMBER(1)     | Y        | **维修套件**                                             |
| MARKFORDELETEA2           | NUMBER(22)    | NOT NULL | **[共有] 删除标记**（0=正常，非 0=已标记删除）                        |
| CREATESTAMPA2             | DATE          | Y        | **[共有] 创建时间戳**                                       |
| MODIFYSTAMPA2             | DATE          | Y        | **[共有] 修改时间戳**                                       |

### 3. WTPARTMASTERKEY — Part Master 键表

对应 Java 类：`wt.part.WTPartMasterKey`

存储 Part 在命名空间下的唯一性约束信息。

| 列名                        | 类型             | 空值       | 说明                        |
| ------------------------- | -------------- | -------- | ------------------------- |
| **IDA2A2**                | NUMBER(22)     | NOT NULL | **[共有] 主键 PK**            |
| WTKEY                     | VARCHAR2(1275) | Y        | **唯一键值**（含编号 + 组织 + 命名空间） |
| IDA3ORGANIZATIONREFERENCE | NUMBER(22)     | Y        | **[共有] 组织引用**             |
| IDA3NAMESPACEREFERENCE    | NUMBER(22)     | Y        | **命名空间引用**                |
| IDA3A4                    | NUMBER(22)     | Y        | **额外引用**                  |

### 4. WTPARTCONFIGSPEC — Part 配置规格表

对应 Java 类：`wt.part.WTPartConfigSpec`

存储 Part 在 BOM 展开时使用的配置规则（视图、有效性等），**决定 BOM 展开的结果**。

| 列名                | 类型         | 空值       | 说明                   |
| ----------------- | ---------- | -------- | -------------------- |
| **IDA2A2**        | NUMBER(22) | NOT NULL | **[共有] 主键 PK**       |
| IDA3A2A5          | NUMBER(22) | Y        | **Baseline 引用**      |
| IDA3A2E5          | NUMBER(22) | Y        | **AsMatured 引用**     |
| IDA3A2F5          | NUMBER(22) | Y        | **Lot Baseline 引用**  |
| IDA3A2C5          | NUMBER(22) | Y        | **有效性引用**            |
| IDA3B2C5          | NUMBER(22) | Y        | **视图引用**             |
| IDA3A2D5          | NUMBER(22) | Y        | **提升通知引用**           |
| IDA3DOMAINREF     | NUMBER(22) | Y        | **[共有] 域引用**         |
| IDA3A2OWNERSHIP   | NUMBER(22) | Y        | **[共有] 所有者引用**       |
| STANDARDACTIVE    | NUMBER(1)  | Y        | **Standard 配置是否生效**  |
| BASELINEACTIVE    | NUMBER(1)  | Y        | **Baseline 是否生效**    |
| EFFECTIVITYACTIVE | NUMBER(1)  | Y        | **有效性是否生效**          |
| ASMATUREDACTIVE   | NUMBER(1)  | Y        | **AsMatured 是否生效**   |
| LOTBASELINEACTIVE | NUMBER(1)  | Y        | **LotBaseline 是否生效** |
| WORKINGINCLUDEDA5 | NUMBER(1)  | Y        | **是否包含工作副本**         |

---

## 二、BOM 结构

BOM（Bill of Materials）是制造业的核心数据结构，记录了产品由哪些物料组成以及用量。BOM 查询是 PLM 系统中最频繁的操作之一。Windchill 通过 `WTPARTUSAGELINK` 表维护层级关系。

### 1. WTPARTUSAGELINK — BOM 使用链接表

对应 Java 类：`wt.part.WTPartUsageLink`

**核心 BOM 表**，记录父件→子件的层级关系。

| 列名                           | 类型            | 空值       | 说明                                          |
| ---------------------------- | ------------- | -------- | ------------------------------------------- |
| **IDA2A2**                   | NUMBER(22)    | NOT NULL | **[共有] 主键 PK**                              |
| IDA3A5（ROLEA）                | NUMBER(22)    | Y        | **[共有] 链接源端 — 父件** → `WTPart.IDA2A2`        |
| IDA3B5（ROLEB）                | NUMBER(22)    | Y        | **[共有] 链接目标端 — 子件** → `WTPartMaster.IDA2A2` |
| IDA2TYPEDEFINITIONREFERENCE  | NUMBER(22)    | Y        | **[共有] 子类型定义引用**                            |
| FINDNUMBER                   | VARCHAR2(600) | Y        | **位号/查找编号**（如 R1、C2 等电路板元件位号）               |
| COMPONENTID                  | VARCHAR2(600) | Y        | **组件 ID**                                   |
| AMOUNTA7                     | NUMBER(22)    | Y        | **用量数量**                                    |
| UNITA7                       | VARCHAR2(90)  | NOT NULL | **数量单位**                                    |
| QUANTITYOPTION               | VARCHAR2(600) | Y        | **数量选项**                                    |
| REFERENCE                    | VARCHAR2(600) | Y        | **参考说明**                                    |
| ALLOCATIONTYPE               | VARCHAR2(600) | Y        | **分配类型**                                    |
| INCLUSIONOPTION              | VARCHAR2(600) | Y        | **包含选项**                                    |
| CADSYNCHRONIZED              | VARCHAR2(600) | Y        | **CAD 同步标志**                                |
| LINENUMBERISNULL             | NUMBER(1)     | Y        | **行号是否为空**                                  |
| VALUEB7                      | NUMBER(22)    | Y        | **行号值**                                     |
| TRACECODE                    | VARCHAR2(3)   | NOT NULL | **跟踪码**                                     |
| SOURCEIDENTIFICATIONISNULL   | NUMBER(1)     | Y        | **来源标识是否为空**                                |
| APPLICATIONTAGSOURCEIDENTIFI | VARCHAR2(600) | Y        | **应用标签**                                    |
| UNIQUEIDSOURCEIDENTIFICATION | VARCHAR2(600) | Y        | **来源唯一 ID**                                 |
| MARKFORDELETEA2              | NUMBER(22)    | NOT NULL | **[共有] 删除标记**（0=正常，非 0=已标记删除）               |
| CREATESTAMPA2                | DATE          | Y        | **[共有] 创建时间戳**                              |
| MODIFYSTAMPA2                | DATE          | Y        | **[共有] 修改时间戳**                              |

> **重要提示**：ROLEB 指向 `WTPartMaster.IDA2A2` 而非 `WTPart.IDA2A2`。BOM 行引用物料主数据而非具体版本。当需要子件的迭代数据时，须通过 `WTPart.IDA3MASTERREFERENCE = WTPartMaster.IDA2A2` 且 `WTPart.LATESTITERATIONINFO = 1` 关联。

### 2. WTPARTSUBSTITUTELINK — 替代件链接表

对应 Java 类：`wt.part.WTPartSubstituteLink`

记录某个 BOM 位置可用哪些物料替代原物料。

| 列名                  | 类型             | 空值       | 说明             |
| ------------------- | -------------- | -------- | -------------- |
| **IDA2A2**          | NUMBER(22)     | NOT NULL | **[共有] 主键 PK** |
| IDA3A5（ROLEA）       | NUMBER(22)     | Y        | **原始件**        |
| IDA3B5（ROLEB）       | NUMBER(22)     | Y        | **替代件**        |
| REPLACEMENTTYPE     | VARCHAR2(600)  | Y        | **替代类型**       |
| REFERENCEDESIGNATOR | VARCHAR2(1200) | Y        | **参考设计符**      |
| IDA3DOMAINREF       | NUMBER(22)     | Y        | **[共有] 域引用**   |
| IDA3A6              | NUMBER(22)     | Y        | **替代件数量**      |
| UNITA6              | VARCHAR2(90)   | Y        | **替代件数量单位**    |

### 3. WTPARTALTERNATELINK — 互换件链接表

对应 Java 类：`wt.part.WTPartAlternateLink`

记录哪些物料之间可互换。

| 列名              | 类型            | 空值       | 说明             |
| --------------- | ------------- | -------- | -------------- |
| **IDA2A2**      | NUMBER(22)    | NOT NULL | **[共有] 主键 PK** |
| IDA3A5（ROLEA）   | NUMBER(22)    | Y        | **件 A**        |
| IDA3B5（ROLEB）   | NUMBER(22)    | Y        | **件 B**        |
| REPLACEMENTTYPE | VARCHAR2(600) | Y        | **替代类型**       |

---

## 三、Part-Document 关联

Part 与 Document 之间可以建立引用或描述关系。这两种关系通过不同的链接表实现，**在实际开发中容易混淆**，需根据业务需求选择正确的关联方式。

### 1. WTPARTREFERENCELINK — Part 引用文档链接表

对应 Java 类：`wt.part.WTPartReferenceLink`

Part 对文档的引用关系（Part → DocumentMaster）。

| 列名                          | 类型         | 空值       | 说明                                 |
| --------------------------- | ---------- | -------- | ---------------------------------- |
| **IDA2A2**                  | NUMBER(22) | NOT NULL | **[共有] 主键 PK**                     |
| IDA3A5（ROLEA）               | NUMBER(22) | Y        | **Part** → `WTPart.IDA2A2`         |
| IDA3B5（ROLEB）               | NUMBER(22) | Y        | **文档** → `WTDocumentMaster.IDA2A2` |
| IDA2TYPEDEFINITIONREFERENCE | NUMBER(22) | Y        | **[共有] 子类型定义引用**                   |

### 2. WTPARTDESCRIBELINK — Part 描述文档链接表

对应 Java 类：`wt.part.WTPartDescribeLink`

Part 被文档描述的关联关系（Part → WTDocument 迭代实例）。

| 列名            | 类型         | 空值       | 说明                                             |
| ------------- | ---------- | -------- | ---------------------------------------------- |
| **IDA2A2**    | NUMBER(22) | NOT NULL | **[共有] 主键 PK**                                 |
| IDA3A5（ROLEA） | NUMBER(22) | Y        | **Part** → `WTPart.IDA2A2`                     |
| IDA3B5（ROLEB） | NUMBER(22) | Y        | **文档** → `WTDocument.IDA2A2`（注意是迭代实例而非 Master） |

---

## 四、Document 管理

Document 是 PDMLink 中另一类核心业务对象，用于管理各类文档（设计文档、工艺文件、质量文件等）。Document 同样遵循 **Master—Iteration** 双层模式。

### 1. WTDOCUMENT — Document 迭代实例表

对应 Java 类：`wt.doc.WTDocument`

| 列名                          | 类型             | 空值       | 说明                                             |
| --------------------------- | -------------- | -------- | ---------------------------------------------- |
| **IDA2A2**                  | NUMBER(22)     | NOT NULL | **[共有] 主键 PK**                                 |
| IDA3MASTERREFERENCE         | NUMBER(22)     | Y        | **[共有] 所属 Master** → `WTDOCUMENTMASTER.IDA2A2` |
| IDA3CONTAINERREFERENCE      | NUMBER(22)     | Y        | **[共有] 容器引用**                                  |
| IDA3DOMAINREF               | NUMBER(22)     | Y        | **[共有] 域引用**                                   |
| IDA3A2OWNERSHIP             | NUMBER(22)     | Y        | **[共有] 所有者引用**                                 |
| IDA3A2STATE                 | NUMBER(22)     | Y        | **[共有] 生命周期状态引用**                              |
| IDA3FORMAT                  | NUMBER(22)     | Y        | **格式引用**                                       |
| IDA3A2LOCK                  | NUMBER(22)     | Y        | **[共有] 锁定引用**                                  |
| IDA3A2FOLDERINGINFO         | NUMBER(22)     | Y        | **[共有] 文件夹引用**                                 |
| IDA3B2FOLDERINGINFO         | NUMBER(22)     | Y        | **[共有] 额外文件夹引用**                               |
| IDA3TEAMID                  | NUMBER(22)     | Y        | **团队引用**                                       |
| IDA3TEAMTEMPLATEID          | NUMBER(22)     | Y        | **团队模板引用**                                     |
| IDA3D2ITERATIONINFO         | NUMBER(22)     | Y        | **[共有] 分支来源引用**                                |
| IDA3E2ITERATIONINFO         | NUMBER(22)     | Y        | **[共有] 分支目标引用**                                |
| IDA3B2ITERATIONINFO         | NUMBER(22)     | Y        | **[共有] 检出引用**                                  |
| IDA3C2ITERATIONINFO         | NUMBER(22)     | Y        | **[共有] 前次迭代引用**                                |
| IDA2TYPEDEFINITIONREFERENCE | NUMBER(22)     | Y        | **[共有] 子类型定义引用**                               |
| LATESTITERATIONINFO         | NUMBER(1)      | Y        | **[共有] 最新迭代标志**（1=最新，0=历史）                     |
| ITERATIONIDA2ITERATIONINFO  | VARCHAR2(180)  | Y        | **[共有] 迭代标识**                                  |
| VERSIONIDA2VERSIONINFO      | VARCHAR2(180)  | Y        | **[共有] 版本标识**                                  |
| VERSIONLEVELA2VERSIONINFO   | NUMBER(22)     | Y        | **[共有] 版本级别编号**                                |
| VERSIONSORTIDA2VERSIONINFO  | VARCHAR2(600)  | Y        | **[共有] 版本排序标识**                                |
| STATEITERATIONINFO          | VARCHAR2(90)   | NOT NULL | **[共有] 生命周期状态值**                               |
| STATESTATE                  | VARCHAR2(600)  | NOT NULL | **[共有] 状态名称**                                  |
| DOCTYPE                     | VARCHAR2(600)  | NOT NULL | **文档子类型**                                      |
| DEPARTMENT                  | VARCHAR2(90)   | NOT NULL | **部门**                                         |
| DESCRIPTION                 | VARCHAR2(4000) | Y        | **描述**                                         |
| TITLE                       | VARCHAR2(192)  | Y        | **标题**                                         |
| ENABLEDTEMPLATE             | NUMBER(1)      | NOT NULL | **是否启用模板**                                     |
| TEMPLATEDTEMPLATE           | NUMBER(1)      | NOT NULL | **是否为模板**                                      |
| PTC_STR_1TYPEINFOWTDOCUMENT | VARCHAR2(1500) | Y        | **类型扩展信息**（IBA 序列化字段）                          |
| MARKFORDELETEA2             | NUMBER(22)     | NOT NULL | **[共有] 删除标记**（0=正常，非 0=已标记删除）                  |
| CREATESTAMPA2               | DATE           | Y        | **[共有] 创建时间戳**                                 |
| MODIFYSTAMPA2               | DATE           | Y        | **[共有] 修改时间戳**                                 |

### 2. WTDOCUMENTMASTER — Document Master 表

对应 Java 类：`wt.doc.WTDocumentMaster`

| 列名                        | 类型            | 空值       | 说明             |
| ------------------------- | ------------- | -------- | -------------- |
| **IDA2A2**                | NUMBER(22)    | NOT NULL | **[共有] 主键 PK** |
| **WTDOCUMENTNUMBER**      | VARCHAR2(96)  | NOT NULL | **文档编号**       |
| **NAME**                  | VARCHAR2(480) | NOT NULL | **文档名称**       |
| DOCTYPE                   | VARCHAR2(600) | NOT NULL | **文档子类型**      |
| IDA3CONTAINERREFERENCE    | NUMBER(22)    | Y        | **[共有] 容器引用**  |
| IDA3ORGANIZATIONREFERENCE | NUMBER(22)    | Y        | **[共有] 组织引用**  |
| SERIES                    | VARCHAR2(600) | Y        | **系列**         |

### 3. WTDOCUMENTMASTERKEY — Document Master 键表

对应 Java 类：`wt.doc.WTDocumentMasterKey`

| 列名                        | 类型             | 空值       | 说明             |
| ------------------------- | -------------- | -------- | -------------- |
| **IDA2A2**                | NUMBER(22)     | NOT NULL | **[共有] 主键 PK** |
| WTKEY                     | VARCHAR2(1275) | Y        | **唯一键值**       |
| IDA3ORGANIZATIONREFERENCE | NUMBER(22)     | Y        | **[共有] 组织引用**  |
| IDA3NAMESPACEREFERENCE    | NUMBER(22)     | Y        | **命名空间引用**     |

### 4. WTDOCUMENTCONFIGSPEC — Document 配置规格表

| 列名                 | 类型            | 空值       | 说明                         |
| ------------------ | ------------- | -------- | -------------------------- |
| **IDA2A2**         | NUMBER(22)    | NOT NULL | **[共有] 主键 PK**             |
| IDA3A2A5           | NUMBER(22)    | Y        | **Baseline 引用**            |
| IDA3A2A2C5         | NUMBER(22)    | Y        | **Baseline ConfigSpec 引用** |
| IDA3B2C5           | NUMBER(22)    | Y        | **Baseline 视图引用**          |
| IDA3A2D5           | NUMBER(22)    | Y        | **提升通知引用**                 |
| IDA3DOMAINREF      | NUMBER(22)    | Y        | **[共有] 域引用**               |
| IDA3A2OWNERSHIP    | NUMBER(22)    | Y        | **[共有] 所有者引用**             |
| LIFECYCLESTATEB2B5 | VARCHAR2(600) | Y        | **生命周期状态**                 |
| STANDARDACTIVE     | NUMBER(1)     | Y        | **Standard 生效标志**          |
| SANDBOXACTIVE      | NUMBER(1)     | Y        | **Sandbox 生效标志**           |
| SMALLBLOB          | BLOB          | Y        | **配置序列化数据**                |

---

## 五、Document 结构

Document 之间可以建立层级结构（父文档→子文档）或依赖关系。类似于 BOM 结构，但适用于文档管理场景。

### 1. WTDOCUMENTUSAGELINK — 文档结构链接表

对应 Java 类：`wt.doc.WTDocumentUsageLink`

类似 BOM 的 `WTPARTUSAGELINK`，用于构建文档的层级结构（文档 → 子文档）。

| 列名                          | 类型         | 空值       | 说明                                  |
| --------------------------- | ---------- | -------- | ----------------------------------- |
| **IDA2A2**                  | NUMBER(22) | NOT NULL | **[共有] 主键 PK**                      |
| IDA3A5（ROLEA）               | NUMBER(22) | Y        | **父文档** → `WTDocument.IDA2A2`       |
| IDA3B5（ROLEB）               | NUMBER(22) | Y        | **子文档** → `WTDocumentMaster.IDA2A2` |
| STRUCTUREORDER              | NUMBER(22) | Y        | **结构排序号**                           |
| IDA2TYPEDEFINITIONREFERENCE | NUMBER(22) | Y        | **[共有] 子类型定义引用**                    |

### 2. WTDOCUMENTDEPENDENCYLINK — 文档依赖链接表

对应 Java 类：`wt.doc.WTDocumentDependencyLink`

| 列名              | 类型            | 空值       | 说明             |
| --------------- | ------------- | -------- | -------------- |
| **IDA2A2**      | NUMBER(22)    | NOT NULL | **[共有] 主键 PK** |
| IDA3A5（ROLEA）   | NUMBER(22)    | Y        | **From 文档**    |
| IDA3B5（ROLEB）   | NUMBER(22)    | Y        | **To 文档**      |
| LINKDESCRIPTION | VARCHAR2(600) | Y        | **依赖描述**       |

---

## 六、EPM / CAD 文档管理

EPM（Engineering Product Management）模块管理 CAD 数据。与普通 Document 不同，EPM 文档记录 CAD 模型的装配关系、空间变换、文件大小等工程属性。**CAD 与 Part 的关系是 PMD（Product Model Data，产品模型数据）集成的关键联结点。**

### 1. EPMDOCUMENT — CAD 文档迭代实例表

对应 Java 类：`wt.epm.EPMDocument`

| 列名                         | 类型             | 空值       | 说明                                              |
| -------------------------- | -------------- | -------- | ----------------------------------------------- |
| **IDA2A2**                 | NUMBER(22)     | NOT NULL | **[共有] 主键 PK**                                  |
| IDA3MASTERREFERENCE        | NUMBER(22)     | Y        | **[共有] 所属 Master** → `EPMDOCUMENTMASTER.IDA2A2` |
| IDA3ROOTITEMREFERENCE      | NUMBER(22)     | Y        | **根装配引用**                                       |
| IDA3CONTAINERREFERENCE     | NUMBER(22)     | Y        | **[共有] 容器引用**                                   |
| IDA3DOMAINREF              | NUMBER(22)     | Y        | **[共有] 域引用**                                    |
| IDA3FORMAT                 | NUMBER(22)     | Y        | **格式引用**                                        |
| IDA3A2STATE                | NUMBER(22)     | Y        | **[共有] 生命周期状态引用**                               |
| IDA3C10                    | NUMBER(22)     | Y        | **外部存储引用**                                      |
| IDA3B10                    | NUMBER(22)     | Y        | **Authoring App 版本引用**                          |
| LATESTITERATIONINFO        | NUMBER(1)      | Y        | **[共有] 最新迭代标志**（1=最新，0=历史）                      |
| ITERATIONIDA2ITERATIONINFO | VARCHAR2(180)  | Y        | **[共有] 迭代标识**                                   |
| VERSIONIDA2VERSIONINFO     | VARCHAR2(180)  | Y        | **[共有] 版本标识**                                   |
| STATEITERATIONINFO         | VARCHAR2(90)   | NOT NULL | **[共有] 生命周期状态值**                                |
| STATESTATE                 | VARCHAR2(600)  | NOT NULL | **[共有] 状态名称**                                   |
| DERIVED                    | NUMBER(1)      | Y        | **是否派生**                                        |
| PLACEHOLDER                | NUMBER(1)      | NOT NULL | **是否占位符**                                       |
| MISSINGDEPENDENTS          | NUMBER(1)      | NOT NULL | **是否缺少依赖**                                      |
| VERIFIED                   | NUMBER(1)      | Y        | **是否已验证**                                       |
| REVISIONNUMBER             | NUMBER(22)     | Y        | **修订号**                                         |
| DBKEYSIZE                  | NUMBER(22)     | Y        | **文件大小**                                        |
| DESCRIPTION                | VARCHAR2(4000) | Y        | **描述**                                          |
| BOXEXTENTS（AX ~ BZ）        | NUMBER(22)     | Y        | **包围盒范围**（6 个值，定义 CAD 模型的三维空间范围）                |
| LENGTHSCALE                | NUMBER(22)     | Y        | **长度比例尺**                                       |
| MARKFORDELETEA2            | NUMBER(22)     | NOT NULL | **[共有] 删除标记**（0=正常，非 0=已标记删除）                   |
| CREATESTAMPA2              | DATE           | Y        | **[共有] 创建时间戳**                                  |
| MODIFYSTAMPA2              | DATE           | Y        | **[共有] 修改时间戳**                                  |

### 2. EPMDOCUMENTMASTER — CAD 文档 Master 表

对应 Java 类：`wt.epm.EPMDocumentMaster`

| 列名                           | 类型             | 空值       | 说明                        |
| ---------------------------- | -------------- | -------- | ------------------------- |
| **IDA2A2**                   | NUMBER(22)     | NOT NULL | **[共有] 主键 PK**            |
| **DOCUMENTNUMBER**           | VARCHAR2(600)  | NOT NULL | **CAD 文档编号**              |
| **CADNAME**                  | VARCHAR2(600)  | NOT NULL | **CAD 文件名**（如 `part.prt`） |
| **NAME**                     | VARCHAR2(1200) | NOT NULL | **CAD 文档名称**              |
| AUTHORINGAPPLICATION         | VARCHAR2(600)  | NOT NULL | **创作工具**（如 `ProE`、`Creo`） |
| OWNERAPPLICATION             | VARCHAR2(600)  | NOT NULL | **属主工具**                  |
| DOCTYPE                      | VARCHAR2(600)  | NOT NULL | **子类型**                   |
| DOCSUBTYPE                   | VARCHAR2(600)  | Y        | **子类型细分**                 |
| GENERICTYPE                  | VARCHAR2(600)  | NOT NULL | **[共有] 类属类型**             |
| COLLAPSIBLE                  | NUMBER(1)      | Y        | **可折叠**                   |
| DEFAULTUNIT                  | VARCHAR2(90)   | NOT NULL | **默认单位**                  |
| GLOBALID                     | VARCHAR2(600)  | Y        | **全局唯一 ID**               |
| IDA3A6                       | NUMBER(22)     | Y        | **外部存储引用**                |
| BRANCHIDA2TYPEDEFINITIONREFE | NUMBER(22)     | Y        | **子类型分支**                 |

### 3. EPMDOCUMENTMASTERKEY — CAD 文档 Master 键表

| 列名         | 类型             | 空值       | 说明             |
| ---------- | -------------- | -------- | -------------- |
| **IDA2A2** | NUMBER(22)     | NOT NULL | **[共有] 主键 PK** |
| WTKEY      | VARCHAR2(1275) | Y        | **唯一键值**       |

---

## 七、EPM 结构

EPM 模块使用多张链接表维护 CAD 数据间的复杂关系，包括引用、描述、成员（带空间变换）和包含关系。**理解这些表的区别对 CAD 数据集成至关重要。**

### 1. EPMREFERENCELINK — CAD 引用链接表

对应 Java 类：`wt.epm.structure.EPMReferenceLink`

记录 CAD 文档之间的引用关系（如装配 → 零件）。

| 列名                | 类型            | 空值       | 说明                      |
| ----------------- | ------------- | -------- | ----------------------- |
| **IDA2A2**        | NUMBER(22)    | NOT NULL | **[共有] 主键 PK**          |
| IDA3A5（ROLEA）     | NUMBER(22)    | Y        | **父 EPMDocument**       |
| IDA3B5（ROLEB）     | NUMBER(22)    | Y        | **子 EPMDocumentMaster** |
| ASSTOREDCHILDNAME | VARCHAR2(600) | Y        | **子件名称**                |
| DEPTYPE           | NUMBER(22)    | Y        | **依赖类型**                |
| REFERENCETYPE     | VARCHAR2(600) | NOT NULL | **引用类型**                |
| REQUIRED          | NUMBER(1)     | Y        | **是否必需**                |
| HASIBAVALUES      | NUMBER(1)     | Y        | **是否有 IBA 值**           |
| UNIQUELINKID      | NUMBER(22)    | Y        | **唯一链接 ID**             |
| UNIQUENDID        | VARCHAR2(600) | Y        | **唯一节点 ID**             |

### 2. EPMDESCRIBELINK — EPM 描述链接表

对应 Java 类：`wt.epm.structure.EPMDescribeLink`

CAD 文档与 Part 之间的描述关系。

| 列名            | 类型         | 空值       | 说明              |
| ------------- | ---------- | -------- | --------------- |
| **IDA2A2**    | NUMBER(22) | NOT NULL | **[共有] 主键 PK**  |
| IDA3A5（ROLEA） | NUMBER(22) | Y        | **WTPart**      |
| IDA3B5（ROLEB） | NUMBER(22) | Y        | **EPMDocument** |
| BUILTFLAG     | NUMBER(1)  | Y        | **是否已构建**       |

### 3. EPMMEMBERLINK — EPM 成员链接表

对应 Java 类：`wt.epm.structure.EPMMemberLink`

记录 EPM 结构中每个成员的详细出现数据，包含空间变换矩阵。**查询 CAD 装配结构应优先使用此表**。

| 列名                   | 类型            | 空值       | 说明                                   |
| -------------------- | ------------- | -------- | ------------------------------------ |
| **IDA2A2**           | NUMBER(22)    | NOT NULL | **[共有] 主键 PK**                       |
| IDA3A5（ROLEA）        | NUMBER(22)    | Y        | **父文档** → `EPMDocument.IDA2A2`       |
| IDA3B5（ROLEB）        | NUMBER(22)    | Y        | **子文档** → `EPMDocumentMaster.IDA2A2` |
| IDA3IDGROUPREFERENCE | NUMBER(22)    | Y        | **ID Group 引用**                      |
| NAME                 | VARCHAR2(600) | Y        | **成员名称**                             |
| ASSTOREDCHILDNAME    | VARCHAR2(600) | Y        | **子件名称**                             |
| IDENTIFIER           | NUMBER(22)    | Y        | **标识符**                              |
| IDENTIFIERSPACENAME  | VARCHAR2(600) | Y        | **标识符空间**                            |
| IDGROUPKEY           | NUMBER(22)    | Y        | **ID Group 键**                       |
| COMPNUMBER           | NUMBER(22)    | Y        | **组件编号**                             |
| COMPREVNUMBER        | NUMBER(22)    | Y        | **组件修订号**                            |
| COMPLAYERIDX         | NUMBER(22)    | Y        | **组件层索引**                            |
| DEPTYPE              | NUMBER(22)    | Y        | **依赖类型**                             |
| AMOUNTC7             | NUMBER(22)    | Y        | **数量**                               |
| UNITC7               | VARCHAR2(90)  | NOT NULL | **单位**                               |
| SUBSTITUTE           | NUMBER(1)     | Y        | **是否替代**                             |
| SUPPRESSED           | NUMBER(1)     | Y        | **是否抑制**                             |
| ANNOTATED            | NUMBER(1)     | Y        | **是否已标注**                            |
| FIXED                | NUMBER(1)     | Y        | **是否固定**                             |
| PLACED               | NUMBER(1)     | Y        | **是否已放置**                            |
| REQUIRED             | NUMBER(1)     | Y        | **是否必需**                             |
| ROTATION（1_0 ~ 3_2）  | NUMBER(22)    | Y        | **旋转矩阵**（9 个分量，定义子件在装配中的旋转姿态）        |
| TRANSLATION（0 ~ 2）   | NUMBER(22)    | Y        | **平移向量**（3 个分量，定义子件在装配中的位置偏移）        |

### 4. EPMCONTAINEDIN — EPM 包含关系表

对应 Java 类：`wt.epm.structure.EPMContainedIn`

| 列名            | 类型            | 空值       | 说明             |
| ------------- | ------------- | -------- | -------------- |
| **IDA2A2**    | NUMBER(22)    | NOT NULL | **[共有] 主键 PK** |
| IDA3A5（ROLEA） | NUMBER(22)    | Y        | **父容器**        |
| IDA3B5（ROLEB） | NUMBER(22)    | Y        | **子成员**        |
| CONTAINEDTYPE | VARCHAR2(600) | NOT NULL | **包含类型**       |
| IDENTIFIER    | VARCHAR2(600) | Y        | **标识符**        |
| LOCKED        | NUMBER(1)     | Y        | **是否锁定**       |
| VERIFYSTATUS  | NUMBER(22)    | Y        | **验证状态**       |

---

## 八、EPM 配置规则

EPM 配置规则控制 CAD 装配结构的展开方式。**构建规则（Build Rule）决定 CAD 结构在不同上下文下的可见性和属性表现。**

### 1. EPMBUILDRULE — EPM 构建规则表

| 列名                     | 类型         | 空值       | 说明                  |
| ---------------------- | ---------- | -------- | ------------------- |
| **IDA2A2**             | NUMBER(22) | NOT NULL | **[共有] 主键 PK**      |
| UNIQUEID               | NUMBER(22) | NOT NULL | **规则唯一 ID**（被其他表引用） |
| BUILDTYPE              | NUMBER(22) | NOT NULL | **构建类型**            |
| IDA3A6                 | NUMBER(22) | Y        | **额外引用**            |
| IDA3A5（ROLEA）          | NUMBER(22) | Y        | **规则属主**            |
| IDA3B5（ROLEB）          | NUMBER(22) | Y        | **规则目标**            |
| ATTRIBUTESONMASTER     | NUMBER(22) | NOT NULL | **Master 属性选项**     |
| ATTRIBUTESONOCCURRENCE | NUMBER(22) | NOT NULL | **Occurrence 属性选项** |
| ATTRIBUTESONLINK       | NUMBER(22) | NOT NULL | **Link 属性选项**       |
| ATTRIBUTESONTARGET     | NUMBER(22) | NOT NULL | **Target 属性选项**     |

### 2. EPMBUILDRULEASSOCIATIONLINK — 构建规则关联表

将构建规则关联到特定对象。

| 列名            | 类型         | 空值       | 说明                        |
| ------------- | ---------- | -------- | ------------------------- |
| BUILDRULEID   | NUMBER(22) | NOT NULL | → `EPMBUILDRULE.UNIQUEID` |
| BUILDTYPE     | NUMBER(22) | NOT NULL | **构建类型**                  |
| IDA3A5（ROLEA） | NUMBER(22) | Y        | **关联父对象**                 |
| IDA3B5（ROLEB） | NUMBER(22) | Y        | **关联子对象**                 |

### 3. EPMDOCCONFIGSPEC — EPM 配置规格表

| 列名                  | 类型         | 空值       | 说明                         |
| ------------------- | ---------- | -------- | -------------------------- |
| **IDA2A2**          | NUMBER(22) | NOT NULL | **[共有] 主键 PK**             |
| IDA3A2A5            | NUMBER(22) | Y        | **Baseline 引用**            |
| IDA3A2D5            | NUMBER(22) | Y        | **有效性配置引用**                |
| IDA3A2C5            | NUMBER(22) | Y        | **文件夹配置引用**                |
| IDA3A2A2E5          | NUMBER(22) | Y        | **Baseline ConfigSpec 引用** |
| IDA3B2E5            | NUMBER(22) | Y        | **Baseline 视图引用**          |
| ASSTOREDACTIVE      | NUMBER(1)  | Y        | **AsStored 生效**            |
| BASELINEACTIVE      | NUMBER(1)  | Y        | **Baseline 生效**            |
| EFFECTIVITYACTIVE   | NUMBER(1)  | Y        | **有效性生效**                  |
| FOLDEREDACTIVE      | NUMBER(1)  | Y        | **文件夹生效**                  |
| LIFECYCLEACTIVE     | NUMBER(1)  | Y        | **生命周期生效**                 |
| SANDBOXACTIVE       | NUMBER(1)  | Y        | **Sandbox 生效**             |
| WORKINGINCLUDED     | NUMBER(1)  | Y        | **包含工作副本**                 |
| BLOB$ASSTOREDCONFIG | BLOB       | Y        | **AsStored 配置序列化数据**       |
| BLOB$SANDBOXCONFIG  | BLOB       | Y        | **Sandbox 配置序列化数据**        |

### 4. EPMVARIANTLINK — EPM 变型链接表

| 列名            | 类型         | 空值       | 说明             |
| ------------- | ---------- | -------- | -------------- |
| **IDA2A2**    | NUMBER(22) | NOT NULL | **[共有] 主键 PK** |
| IDA3A5（ROLEA） | NUMBER(22) | Y        | **父件**         |
| IDA3B5（ROLEB） | NUMBER(22) | Y        | **变型子件**       |
| REQUIRED      | NUMBER(1)  | Y        | **是否必需**       |

### 5. EPMASSTOREDCONFIG — 存储时配置表

| 列名                | 类型            | 空值       | 说明             |
| ----------------- | ------------- | -------- | -------------- |
| **IDA2A2**        | NUMBER(22)    | NOT NULL | **[共有] 主键 PK** |
| CONFIGURATIONTYPE | VARCHAR2(600) | Y        | **配置类型**       |
| DIRTY             | NUMBER(1)     | Y        | **是否脏标记**      |

### 6. EPMASSTOREDMEMBER — 存储时成员表

| 列名            | 类型         | 空值       | 说明             |
| ------------- | ---------- | -------- | -------------- |
| **IDA2A2**    | NUMBER(22) | NOT NULL | **[共有] 主键 PK** |
| IDA3A5（ROLEA） | NUMBER(22) | Y        | **父件**         |
| IDA3B5（ROLEB） | NUMBER(22) | Y        | **子件**         |
| SUBSTITUTE    | NUMBER(1)  | Y        | **是否替代**       |
| OWNER         | NUMBER(1)  | Y        | **是否属主**       |

---

## 九、内容存储

内容存储是 PDMLink 中最关键的基础设施之一。**所有文件**（文档附件、CAD 文件、缩略图）通过以下三张表关联存储，形成一个完整的引用链。

```
业务对象（WTDocument/EPMDocument）
       ↓ ROLEA（IDA3A5）
HOLDERTOCONTENT
       ↓ ROLEB（IDA3B5）
APPLICATIONDATA（文件元数据）
       ↓ IDA3A5
FVITEM（存储映射）
       ↓ UNIQUESEQUENCENUMBER → 转 14 位十六进制
Vault 物理文件
```

### 1. APPLICATIONDATA — 应用数据表（内容文件元数据）

对应 Java 类：`wt.content.ApplicationData`

存储上传文件的元数据信息（文件名、大小、角色等）。

| 列名                 | 类型             | 空值       | 说明                                                                         |
| ------------------ | -------------- | -------- | -------------------------------------------------------------------------- |
| **IDA2A2**         | NUMBER(22)     | NOT NULL | **[共有] 主键 PK**                                                             |
| IDA3A5             | NUMBER(22)     | Y        | **外键** → `FVITEM.IDA2A2`（文件存储映射）                                           |
| IDA3A4             | NUMBER(22)     | Y        | **StreamInfo 引用**                                                          |
| IDA3B4             | NUMBER(22)     | Y        | **Expression 引用**                                                          |
| IDA3C4             | NUMBER(22)     | Y        | **Transfer 引用**                                                            |
| **FILENAME**       | VARCHAR2(768)  | Y        | **原始文件名**（含扩展名）                                                            |
| **FILESIZE**       | NUMBER(22)     | Y        | **文件大小（字节）**                                                               |
| **ROLE**           | VARCHAR2(600)  | NOT NULL | **文件角色**：`PRIMARY`（主内容）、`SECONDARY`（附件）、`THUMBNAIL`（缩略图）、`THUMBNAIL_SMALL` |
| COMMENTS           | VARCHAR2(4000) | Y        | **注释**                                                                     |
| DESCRIPTION        | VARCHAR2(4000) | Y        | **描述**                                                                     |
| STREAMID           | NUMBER(22)     | Y        | **流 ID**（内容去重，相同哈希的文件共享存储）                                                 |
| CHECKSUM           | NUMBER(22)     | Y        | **校验和**                                                                    |
| AUTHOREDBY         | VARCHAR2(768)  | Y        | **作者**                                                                     |
| CATEGORY           | VARCHAR2(600)  | Y        | **类别**                                                                     |
| DISTRIBUTABLE      | NUMBER(1)      | Y        | **是否可分发**                                                                  |
| INTENTTOCHANGE     | NUMBER(1)      | Y        | **变更意图**                                                                   |
| STALE              | NUMBER(1)      | Y        | **是否过期**                                                                   |
| TOOLNAME           | VARCHAR2(240)  | Y        | **创建工具名称**                                                                 |
| TOOLVERSION        | VARCHAR2(240)  | Y        | **创建工具版本**                                                                 |
| FILEVERSION        | VARCHAR2(240)  | Y        | **文件版本**                                                                   |
| UPLOADEDFROMPATH   | VARCHAR2(4000) | Y        | **上传路径**                                                                   |
| BLOB$CLIENTDATA    | BLOB           | Y        | **客户端数据 Blob**                                                             |
| ISCHAPTEREDCONTENT | NUMBER(1)      | NOT NULL | **是否分章内容**                                                                 |

### 2. HOLDERTOCONTENT — 内容持有者关联表

对应 Java 类：`wt.content.HolderToContent`

将业务对象（`WTDocument` / `EPMDocument`）与内容文件关联起来。

| 列名            | 类型         | 空值       | 说明                                            |
| ------------- | ---------- | -------- | --------------------------------------------- |
| **IDA2A2**    | NUMBER(22) | NOT NULL | **[共有] 主键 PK**                                |
| IDA3A5（ROLEA） | NUMBER(22) | Y        | **持有者** → `WTDocument` / `EPMDocument.IDA2A2` |
| IDA3B5（ROLEB） | NUMBER(22) | Y        | **内容** → `APPLICATIONDATA.IDA2A2`             |

### 3. FVITEM — File Vault Item 表

对应 Java 类：`wt.fv.FvItem`

存储文件在 Vault 中的物理存储映射信息。

| 列名                       | 类型         | 空值       | 说明                                     |
| ------------------------ | ---------- | -------- | -------------------------------------- |
| **IDA2A2**               | NUMBER(22) | NOT NULL | **[共有] 主键 PK**                         |
| **UNIQUESEQUENCENUMBER** | NUMBER(22) | Y        | **唯一序列号**，转换为 14 位十六进制即为 vault 中的物理文件名 |
| IDA3A4                   | NUMBER(22) | Y        | **FvMaster 引用**                        |
| STREAMID                 | NUMBER(22) | Y        | **流 ID**（内容去重标识）                       |
| QUARANTINED              | NUMBER(1)  | Y        | **是否隔离**                               |
| REVAULTSESSIONID         | NUMBER(22) | Y        | **重新归档会话 ID**                          |

---

## 十、常用查询模式

以下 SQL 查询模式为项目开发中高频使用的典型场景，可直接复制使用。

### 1. BOM 查询（查子件）

```sql
select childpm.wtpartnumber, childpm.name, l.amounta7 as qty, l.findnumber
  from wtpartusagelink l,
       wtpart parentp,
       wtpartmaster parentpm,
       wtpartmaster childpm
 where l.ida3a5 = parentp.ida2a2
   and parentp.ida3masterreference = parentpm.ida2a2
   and upper(parentpm.wtpartnumber) = upper('{PART_NUMBER}')
   and parentp.latestiterationinfo = 1
   and l.ida3b5 = childpm.ida2a2
 order by childpm.wtpartnumber;
```

### 2. Part 关联文档查询

```sql
-- WTPARTREFERENCELINK（Part → DocumentMaster）
select 'REF' as link_type, childdm.wtdocumentnumber, childdm.name
  from WTPARTREFERENCELINK l,
       wtpart p,
       wtpartmaster pm,
       wtdocumentmaster childdm
 where l.ida3a5 = p.ida2a2
   and p.ida3masterreference = pm.ida2a2
   and upper(pm.wtpartnumber) = upper('{PART_NUMBER}')
   and l.ida3b5 = childdm.ida2a2;

-- WTPARTDESCRIBELINK（Part → WTDocument）
select 'DESC' as link_type, childdm.wtdocumentnumber, childdm.name
  from WTPARTDESCRIBELINK l,
       wtpart p,
       wtpartmaster pm,
       wtdocument childd,
       wtdocumentmaster childdm
 where l.ida3a5 = p.ida2a2
   and p.ida3masterreference = pm.ida2a2
   and upper(pm.wtpartnumber) = upper('{PART_NUMBER}')
   and l.ida3b5 = childd.ida2a2
   and childd.ida3masterreference = childdm.ida2a2
   and childd.latestiterationinfo = 1;
```

### 3. 文档内容文件查询

```sql
select a.filename, a.filesize, a.role
  from APPLICATIONDATA a,
       HOLDERTOCONTENT h,
       wtdocument d,
       wtdocumentmaster dm
 where h.ida3a5 = d.ida2a2
   and d.ida3masterreference = dm.ida2a2
   and upper(dm.wtdocumentnumber) = upper('{DOC_NUMBER}')
   and d.latestiterationinfo = 1
   and h.ida3b5 = a.ida2a2;
```

### 4. 文档结构查询（父子文档）

```sql
select childdm.wtdocumentnumber, childdm.name, l.structureorder
  from WTDOCUMENTUSAGELINK l,
       wtdocument parentd,
       wtdocumentmaster parentdm,
       wtdocumentmaster childdm
 where l.ida3a5 = parentd.ida2a2
   and parentd.ida3masterreference = parentdm.ida2a2
   and upper(parentdm.wtdocumentnumber) = upper('{DOC_NUMBER}')
   and parentd.latestiterationinfo = 1
   and l.ida3b5 = childdm.ida2a2
 order by l.structureorder;
```

### 5. Where-Used 查询（Part 被哪些装配使用）

```sql
select parentpm.wtpartnumber, parentpm.name
  from wtpartusagelink l,
       wtpart parentp,
       wtpartmaster parentpm,
       wtpartmaster childpm
 where l.ida3b5 = childpm.ida2a2
   and upper(childpm.wtpartnumber) = upper('{PART_NUMBER}')
   and l.ida3a5 = parentp.ida2a2
   and parentp.ida3masterreference = parentpm.ida2a2
   and parentp.latestiterationinfo = 1
 order by parentpm.wtpartnumber;
```

### 6. EPM 结构查询（CAD 装配）

`EPMMEMBERLINK` 存储 CAD 装配的实际层级结构，包含子件数量和空间变换信息。`EPMREFERENCELINK` 仅记录引用依赖关系，无数量信息。**查询 CAD 装配结构应优先使用 EPMMEMBERLINK**。

```sql
select childm.cadname, childm.documentnumber, childm.name,
       m.amountc7 as qty, m.asstoredchildname
  from EPMMEMBERLINK m,
       epmdocument parentd,
       epmdocumentmaster parentm,
       epmdocument childd,
       epmdocumentmaster childm
 where m.ida3a5 = parentd.ida2a2
   and parentd.ida3masterreference = parentm.ida2a2
   and upper(parentm.documentnumber) = upper('{CAD_NUMBER}')
   and parentd.latestiterationinfo = 1
   and m.ida3b5 = childd.ida2a2
   and childd.ida3masterreference = childm.ida2a2
   and childd.latestiterationinfo = 1
 order by childm.cadname;
```

### 7. Part 关联参考文档完整查询（含内容文件）

从 Part 出发，一路查到文件存储信息。此查询**同时覆盖 REFERENCELINK 和 DESCRIBELINK**，并关联到文档的内容文件和 vault 存储序列号，适用于 BOM 文档批量导出、附件备份等场景。

```sql
select pm.wtpartnumber        as 物料号,
       dm.wtdocumentnumber    as 文档号,
       dm.name                as 文档名称,
       a.filename             as 文件名,
       a.filesize             as 文件大小（字节）,
       a.role                 as 文件角色,
       fv.uniquesequencenumber as 存储序列号
  from wtpart p,
       wtpartmaster pm,
       WTPARTREFERENCELINK l,
       wtdocumentmaster dm,
       wtdocument d,
       HOLDERTOCONTENT h,
       APPLICATIONDATA a,
       FVITEM fv
 where p.ida3masterreference = pm.ida2a2
   and upper(pm.wtpartnumber) = upper('{PART_NUMBER}')
   and p.latestiterationinfo = 1
   and l.ida3a5 = p.ida2a2
   and l.ida3b5 = dm.ida2a2
   and d.ida3masterreference = dm.ida2a2
   and d.latestiterationinfo = 1
   and h.ida3a5 = d.ida2a2
   and h.ida3b5 = a.ida2a2
   and a.ida3a5 = fv.ida2a2
union
select pm.wtpartnumber,
       dm.wtdocumentnumber,
       dm.name,
       a.filename,
       a.filesize,
       a.role,
       fv.uniquesequencenumber
  from wtpart p,
       wtpartmaster pm,
       WTPARTDESCRIBELINK l,
       wtdocument d,
       wtdocumentmaster dm,
       HOLDERTOCONTENT h,
       APPLICATIONDATA a,
       FVITEM fv
 where p.ida3masterreference = pm.ida2a2
   and upper(pm.wtpartnumber) = upper('{PART_NUMBER}')
   and p.latestiterationinfo = 1
   and l.ida3a5 = p.ida2a2
   and l.ida3b5 = d.ida2a2
   and d.ida3masterreference = dm.ida2a2
   and d.latestiterationinfo = 1
   and h.ida3a5 = d.ida2a2
   and h.ida3b5 = a.ida2a2
   and a.ida3a5 = fv.ida2a2
 order by 文档号, 文件角色;
```

### 8. Part 关联文档 Where-Used（文档被哪些 Part 引用）

给定文档号，反向查询引用了该文档的所有 Part，适用于变更影响分析、文档归档前评估等场景。

```sql
select pm.wtpartnumber, pm.name, '参考' as link_type
  from WTPARTREFERENCELINK l,
       wtpart p,
       wtpartmaster pm,
       wtdocumentmaster dm
 where l.ida3b5 = dm.ida2a2
   and upper(dm.wtdocumentnumber) = upper('{DOC_NUMBER}')
   and l.ida3a5 = p.ida2a2
   and p.ida3masterreference = pm.ida2a2
   and p.latestiterationinfo = 1
union
select pm.wtpartnumber, pm.name, '描述' as link_type
  from WTPARTDESCRIBELINK l,
       wtpart p,
       wtpartmaster pm,
       wtdocument d,
       wtdocumentmaster dm
 where l.ida3b5 = d.ida2a2
   and d.ida3masterreference = dm.ida2a2
   and upper(dm.wtdocumentnumber) = upper('{DOC_NUMBER}')
   and d.latestiterationinfo = 1
   and l.ida3a5 = p.ida2a2
   and p.ida3masterreference = pm.ida2a2
   and p.latestiterationinfo = 1
 order by link_type, pm.wtpartnumber;
```
