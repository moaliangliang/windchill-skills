# wc-codebase: 公司代码库参考与复用 Skill

## 适用场景
需要参考公司已有 Windchill 定制代码、查找类似实现、复用现有工具类、了解公司编码规范。

## 核心约束

### 规则 1: 生成代码前先查代码库
- 在编写任何 Windchill 定制代码前，先用 `search_codebase` 搜索公司是否已有类似实现
- 关键词建议：使用核心对象名（WTPart、WTDocument）+ 功能关键词（Export、Listener）
- 如果找到类似代码，优先复用或参考其模式

### 规则 2: 遵循公司现有编码风格
- 包命名规范：`com.{company}.{module}.{type}`（如 `com.export.part.action`）
- 类命名规范：功能 + 类型后缀（如 ExportCADActionDelegate、PartCreateListener）
- 资源文件命名：`*Resource.java`（英文）、`*Resource_zh_CN.java`（中文）

### 规则 3: 使用公司已有的工具类
- 如 `ExportCADProcessor` 中有 `sanitize()`、`coerce()` 工具方法
- 如 `PartAutoExportService` 中有 BOM 遍历 + CAD 打包的完整逻辑
- 优先使用公司已有工具类，不重复造轮子

---

## 开发模式

### 模式 A: 搜索公司类似实现

```java
// 先查代码库，再写代码
search_codebase("关键词") 
// 示例关键词: "ActionDelegate" "WTPart" "CustomEventListener" "RemoteAccess"

// MCP 通过 skill_mcp 工具调用，工具名：windchill-mcp
// 方式：skill_mcp(mcp_name="windchill-mcp", tool_name="search_codebase", arguments="...")
```

**重要配置：**
- 项目根目录下的 `opencode.json` 包含 MCP 配置
- 修改配置后需**重启 OpenCode** 使配置生效
```

### 模式 B: 理解公司项目结构

```
customization/
├── export_cad/                ← CAD 导出功能
│   └── src/com/export/part/
│       ├── action/            ← ActionDelegate + Processor
│       │   ├── ExportCADActionDelegate.java
│       │   ├── ExportCADProcessor.java
│       │   └── export-cad-action-model.xml
│       └── resource/          ← 国际化资源
│           ├── ExportCADResource.java
│           ├── ExportCADResource_en.java
│           └── ExportCADResource_zh_CN.java
│
└── part_validate_export/      ← 部件校验与自动导出
    └── src/com/export/part/
        ├── listener/          ← 事件监听器
        │   └── PartCreateListener.java
        ├── resource/          ← 国际化资源
        │   ├── PartCreateResource.java
        │   ├── PartCreateResource_en.java
        │   └── PartCreateResource_zh_CN.java
        └── service/           ← 业务服务
            └── PartAutoExportService.java
```

### 模式 C: 公司现有代码模式参考

| 模式 | 参考文件 | 说明 |
|------|---------|------|
| ActionDelegate | `ExportCADActionDelegate.java` | 右键菜单操作 + URL 生成 |
| Processor | `ExportCADProcessor.java` | 服务端业务处理 |
| Event Listener | `PartCreateListener.java` | 使用 @CustomEventListener + @Event |
| 自动导出服务 | `PartAutoExportService.java` | BOM 遍历 + 文件打包 |
| Action Model XML | `export-cad-action-model.xml` | 操作注册配置 |
| 资源文件 | `*Resource.java` | 国际化 i18n 实现 |

---

## 关键代码片段参考

### 1. Event Listener 模式（PartCreateListener.java）

```java
@CustomEventListener
public class PartCreateListener {

    @Event(eventClass = PersistenceManagerEvent.class, eventKey = "PRE_STORE")
    public void validateUnit(PersistenceManagerEvent event) throws WTException {
        Object target = event.getEventTarget();
        if (!(target instanceof WTPart)) return;
        WTPart part = (WTPart) target;
        if (part.isPersistent()) return;  // 仅新建时校验
        // 业务逻辑...
    }

    @Event(eventClass = PersistenceManagerEvent.class, eventKey = "POST_STORE")
    public void triggerExport(PersistenceManagerEvent event) {
        // 创建成功后处理
    }
}
```

### 2. CAD 文档关联查询模式

```java
PartDocService partDocService = StandardPartDocService.newStandardPartDocService();
WTArrayList partList = new WTArrayList();
partList.add(part);
WTKeyedMap cadMap = partDocService.getAssociatedCADDocuments(partList);
// 遍历 cadMap 获取 EPMDocument
```

### 3. 工具方法模式

```java
private static String sanitize(String name) {
    return name.replaceAll("[\\\\/:*?\"<>|]", "_")
               .replaceAll("\\s+", "_").trim();
}
private static String coerce(String s) {
    return s != null ? s : "unknown";
}
```

---

## 输出检查清单
- [ ] 生成代码前已搜索公司代码库确认没有类似实现
- [ ] 包名、类名遵循公司命名规范
- [ ] 国际化资源文件命名正确（默认+中文）
- [ ] 如有已有工具类优先复用
- [ ] 参考了公司现有项目的 Action/Processor/Listener 模式
