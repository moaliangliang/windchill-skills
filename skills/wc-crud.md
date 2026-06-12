# wc-crud: Windchill 对象 CRUD 开发 Skill

## 适用场景
WTPart（部件）、WTDocument（文档）、WTChangeOrder2（变更单）等 Windchill 业务对象的创建、读取、更新、删除、查询操作。

## 核心约束

### 规则 1: 对象操作必须通过 Service/Helper
- 禁止直接调用 `new WTPart()` 构造函数创建 Windchill 持久化对象
- 必须使用对应的 Service 或 Helper 类：如 `WTPartHelper.service`、`WTPartService`
- 新建对象用 `WTNewObject` 或对应的 `new*` 工厂方法

### 规则 2: OID 处理必须使用 ReferenceFactory
- 对象和 OID 字符串之间的转换必须使用 `wt.fc.ReferenceFactory`
- 示例：`REF_FACTORY.getReference(oid).getObject()` 或 `REF_FACTORY.getReferenceString(obj)`

### 规则 3: 事务管理
- 写操作必须在事务内执行：`wt.pom.Transaction`
- 查询操作不需要事务

### 规则 4: ConfigSpec 管理版本
- 使用 `LatestConfigSpec` 获取最新版本
- 使用 `BaselineConfigSpec` 获取基线版本
- 使用 `EffectivityConfigSpec` 获取生效版本
- ConfigSpec 类在 `wt.vc.config` 包（当前知识库未索引，但属于标准 Windchill API）

---

## 开发模式

### 模式 A: 创建对象

```java
import wt.fc.Persistable;
import wt.fc.ReferenceFactory;
import wt.fc.WTObject;
import wt.part.WTPart;
import wt.part.WTPartHelper;
import wt.part.WTPartMaster;
import wt.util.WTException;
import wt.vc.config.LatestConfigSpec;

// 创建 WTPart
WTPartMaster master = WTPartHelper.service.newWTPartMaster("编号", "名称");
WTPart part = (WTPart) master.getLatestVersion(new LatestConfigSpec());
part.setDescription("描述信息");
// 保存...
```

### 模式 B: 查询对象（通过 Service）

```java
import wt.fc.QueryResult;
import wt.fc.PersistenceHelper;
import wt.fc.ReferenceFactory;
import wt.query.QuerySpec;
import wt.query.SearchCondition;
import wt.part.WTPart;

// 按编号查找
QuerySpec qs = new QuerySpec(WTPart.class);
SearchCondition sc = new SearchCondition(WTPart.class, "number", "=", "目标编号");
qs.appendSearchCondition(sc);
QueryResult qr = PersistenceHelper.manager.find(qs);
while (qr.hasMoreElements()) {
    WTPart part = (WTPart) qr.nextElement();
    // 处理
}
```

### 模式 C: 修改对象

```java
import wt.fc.PersistenceHelper;
import wt.fc.ReferenceFactory;

// 获取对象
WTPart part = (WTPart) REF_FACTORY.getReference(oid).getObject();
// 修改属性
part.setName("新名称");
part.setDescription("新描述");
// 持久化
PersistenceHelper.manager.modify(part);
```

### 模式 D: 遍历 BOM 结构

```java
import wt.fc.QueryResult;
import wt.fc.collections.WTArrayList;
import wt.part.WTPart;
import wt.part.WTPartHelper;
import wt.vc.config.ConfigSpec;
import wt.vc.config.LatestConfigSpec;

ConfigSpec configSpec = new LatestConfigSpec();
QueryResult children = WTPartHelper.service.getUsesWTPartsWithOccurrences(parentPart, configSpec);
while (children.hasMoreElements()) {
    Object[] row = (Object[]) children.nextElement();
    WTPartUsageLink link = (WTPartUsageLink) row[0];
    WTPart childPart = (WTPart) row[1];
    // 处理子件
    double quantity = link.getQuantity().doubleValue();
}
```

### 模式 E: 文档操作

```java
import wt.doc.WTDocument;
import wt.doc.WTDocumentHelper;
import wt.doc.WTDocumentMaster;
import wt.content.ContentItem;
import wt.content.ContentRoleType;
import wt.content.ApplicationData;

// 创建文档
WTDocumentMaster docMaster = WTDocumentHelper.service.newWTDocumentMaster("DOC-001", "文档名称");
WTDocument doc = (WTDocument) docMaster.getLatestVersion(new LatestConfigSpec());

// 获取主内容
ContentItem[] items = doc.getContentItems(ContentRoleType.PRIMARY);
if (items != null) {
    for (ContentItem item : items) {
        if (item instanceof ApplicationData) {
            ApplicationData appData = (ApplicationData) item;
            File file = appData.getFile();
        }
    }
}
```

---

## 关键 API 速查

### 常用对象类

| 类 | 所在包 | 用途 |
|---------|--------|------|
| `WTPart` | `wt.part` | 部件对象 |
| `WTPartMaster` | `wt.part` | 部件主数据 |
| `WTPartHelper` | `wt.part` | 部件 Service 入口 |
| `WTDocument` | `wt.doc` | 文档对象 |
| `WTDocumentMaster` | `wt.doc` | 文档主数据 |
| `WTDocumentHelper` | `wt.doc` | 文档 Service 入口 |
| `WTChangeOrder2` | `wt.change2` | 变更单 |
| `WTChangeRequest2` | `wt.change2` | 变更请求 |
| `ChangeActivity2` | `wt.change2` | 变更活动 |
| `EPMDocument` | `wt.epm` | CAD 文档 |
| `EPMDocumentMaster` | `wt.epm` | CAD 文档主数据 |

### 核心 Service 类

| 类 | 用途 |
|------|--------|
| `wt.fc.PersistenceHelper` | 通用 CRUD（find/modify/delete） |
| `wt.fc.ReferenceFactory` | OID 与对象互转 |
| `WTPartHelper.service` | 部件相关操作 |
| `WTDocumentHelper.service` | 文档相关操作 |

### 配置规范（ConfigSpec）

| 类 | 用途 |
|------|--------|
| `LatestConfigSpec` | 最新版本配置 |
| `BaselineConfigSpec` | 基线配置 |
| `EffectivityConfigSpec` | 生效配置 |

> 🔍 需要更多 API 详情？调用 MCP 工具 `search_api("关键词")` 或 `lookup_class("类名")`
> MCP 工具名：`windchill-mcp`

---

## 公司代码库参考
> 🔍 查找公司已有 CRUD 实现：调用 MCP 工具 `search_codebase("WTPart")` 或 `search_codebase("WTDocument")`

---

## 输出检查清单
- [ ] 持久化对象创建使用 `new*` 工厂方法，而非直接 `new`
- [ ] OID 转换使用 `ReferenceFactory`，非字符串拼接
- [ ] 查询操作使用 `QuerySpec` + `SearchCondition` 或 Service 方法
- [ ] ConfigSpec 用于版本控制
- [ ] BOM 遍历使用 `getUsesWTPartsWithOccurrences` 方法
- [ ] 写操作在事务内执行
