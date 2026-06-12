# wc-action: Windchill Action/Operation 开发 Skill

## 适用场景
创建右键菜单操作、按钮、URL Delegate、Action Delegate、Processor、服务端处理逻辑

## 核心约束（必须遵守）

### 规则 1: API 必须来自真实来源
- Windchill API 类名、方法签名、继承关系必须查 MCP 验证
- **禁止** 凭空生成以下类型的 API：
  - 不存在的 Service 方法
  - 错误的继承层次（如 `WTPart` 不继承 `wt.fc.Persistable` 而是 `wt.fc.ObjectReference`）
  - 自定义注解（Windchill 不使用 Spring 注解）

### 规则 2: 开发模式必须遵循 Windchill 规范
- Action 必须实现 `wt.enterprise.ActionDelegate`
- URL Action 必须同时实现 `wt.enterprise.URLActionDelegate`
- Processor 必须实现 `wt.method.RemoteAccess` 或 `wt.method.RemoteMethodServer`
- Resource Bundle 必须继承 `wt.util.resource.WTListResourceBundle`
- Action Model XML 使用 PTC actionmodel schema

### 规则 3: Resource Bundle 国际化规则
- key 使用全小写点分隔格式（如 `export.cad.action.label`）
- `@WTEntry` 注解必须包含 description
- 中文字符串放在 `*_zh_CN.java` 文件中，文件名严格遵循 `*Resource_zh_CN.java`

### 规则 4: 代码生成后必须验证
- 检查所有 import 在 Windchill API 中是否存在
- 检查继承/实现接口是否正确
- 检查 OID 处理方式是否标准（使用 `ReferenceFactory`）

---

## 开发模式

### 模式 A: ActionDelegate + URLActionDelegate（最常用）

**适用：** 右键菜单操作、页面按钮

**文件清单：**
1. `XxxActionDelegate.java` — 控制逻辑（valid/enableable/URL）
2. `XxxProcessor.java` — 业务处理（如果操作复杂）
3. `XxxResource.java` — 国际化资源（英文）
4. `XxxResource_zh_CN.java` — 国际化资源（中文）
5. `xxx-action-model.xml` — 注册到右键菜单

**代码模板：**

```java
// ===== ActionDelegate =====
package com.yourco.action;

import wt.enterprise.ActionDelegate;
import wt.enterprise.URLActionDelegate;
import wt.fc.ReferenceFactory;
import wt.util.WTException;
import wt.util.WTPropertyVetoException;
import java.util.Locale;

public class YourActionDelegate implements ActionDelegate, URLActionDelegate {

    private static final ReferenceFactory REF_FACTORY = new ReferenceFactory();
    private String actionName;
    private String classURL;

    @Override
    public Boolean valid(Object obj) {
        // TODO: 判断 obj 是否适用于你的操作
        return (obj instanceof wt.part.WTPart);
    }

    @Override
    public Boolean enableable(Object obj) throws WTException {
        // TODO: 判断操作是否可启用
        return valid(obj);
    }

    @Override
    public String URL(Object obj) throws WTException {
        // URL 格式: /包路径/Processor名?oid=xxx
        String oid = REF_FACTORY.getReferenceString(obj);
        return "/com/yourco/action/YourProcessor?oid=" + oid;
    }

    // getActionName/setActionName/getClassURL/setClassURL + getURLLabel

    @Override
    public String getActionName() { return actionName; }
    @Override
    public void setActionName(String n) throws WTPropertyVetoException { this.actionName = n; }
    @Override
    public String getClassURL() { return classURL; }
    @Override
    public void setClassURL(String u) throws WTPropertyVetoException { this.classURL = u; }
    @Override
    public String getURLLabel(Locale l) { return null; }
}
```

```java
// ===== Processor =====
package com.yourco.action;

import wt.method.RemoteAccess;
import wt.util.WTException;

public class YourProcessor implements RemoteAccess {

    public void process(String oid) throws WTException {
        // TODO: 业务逻辑
    }
}
```

```xml
<!-- ===== action-model.xml ===== -->
<actionmodel version="11.0.0"
    xmlns="http://www.ptc.com/actionmodel"
    xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
    xsi:schemaLocation="http://www.ptc.com/actionmodel">

    <action name="yourAction"
            resourceBundle="com.yourco.resource.YourResource"
            label="your.action.label"
            delegate="com.yourco.action.YourActionDelegate">
        <command class="com.yourco.action.YourActionDelegate" method="URL"/>
    </action>

    <actionlist id="part_rightclick_menu">
        <addAction name="yourAction" position="last"/>
    </actionlist>
</actionmodel>
```

### 模式 B: 纯 Processor（无界面操作）

**适用：** 后台批处理、调度任务、服务调用

```java
package com.yourco.processor;

import wt.method.RemoteAccess;
import wt.util.WTException;

public class BatchProcessor implements RemoteAccess {

    public void execute() throws WTException {
        // 批处理逻辑
    }
}
```

### 模式 C: WFCA（Windchill 命令框架）

**适用：** InfoPage 按钮、详细页面操作

---

## 关键 API 速查

### Action/Delegate API
| 类/接口 | 所在包 | 用途 |
|---------|--------|------|
| `ActionDelegate` | `wt.enterprise` | 操作 delegate 接口 |
| `URLActionDelegate` | `wt.enterprise` | URL 操作的 delegate 接口 |
| `RemoteAccess` | `wt.method` | Processor 标记接口 |
| `WTListResourceBundle` | `wt.util.resource` | 资源文件基类 |
| `ReferenceFactory` | `wt.fc` | OID 和对象互转 |

### 常用右键菜单 actionlist ID
| actionlist ID | 位置 |
|--------------|------|
| `part_rightclick_menu` | 部件右键 |
| `doc_rightclick_menu` | 文档右键 |
| `changeable_rightclick_menu` | 变更对象右键 |
| `part_info_page_actions` | 部件详情页按钮 |
| `part_table_toolbar` | 部件列表工具栏 |

### Resource Bundle 文件名规范
| 文件 | 用途 |
|------|------|
| `XxxResource.java` | 默认语言（英文） |
| `XxxResource_zh_CN.java` | 简体中文 |
| `XxxResource_de.java` | 德语 |
| `XxxResource_ja.java` | 日语 |

> 🔍 需要更多 API 详情？调用 MCP 工具 `lookup_api(class-name)` 查询完整签名

---

## 公司代码库参考
> 🔍 查找公司已有类似实现：调用 MCP 工具 `search_codebase("your-query")`
> 例如：`search_codebase("action delegate WTPart")` 返回公司现有 ActionDelegate 实现

---

## 输出检查清单（LLM 自检）
生成代码后，逐项确认：

- [ ] `ActionDelegate` 接口方法已全部实现（valid, enableable）
- [ ] `URLActionDelegate` 接口方法已全部实现（URL, getURLLabel, getActionName/setActionName, getClassURL/setClassURL）
- [ ] Processor 类实现了 `RemoteAccess`
- [ ] Resource Bundle 的 key 命名规范：全小写，点分隔
- [ ] Action Model XML 的 schema 版本正确
- [ ] `position` 属性使用 `last` / `first` / `separator` 等合法值
- [ ] Delegate 的 `URL()` 返回格式为 `/包路径/Processor名?oid=xxx`
- [ ] 中文字符串已放入 `*_zh_CN.java` 而非默认资源文件
