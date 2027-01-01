# -*- coding: utf-8 -*-
"""Start Build: download loader metadata and pack project by type.

No Java / Gradle compile. Network failure is logged and does not fake data.
Internal keys stay in English; UI labels are Chinese.
"""
import json
import os
import re
import zipfile
from datetime import datetime
from urllib.request import Request, urlopen

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QPushButton, QPlainTextEdit, QGroupBox, QLabel,
    QMessageBox, QFileDialog, QApplication,
)

LOADERS = {
    "Fabric": {
        "meta": "https://maven.fabricmc.net/net/fabricmc/fabric-loader/maven-metadata.xml",
        "entry": "fabric.mod.json",
        "desc": "轻量主流社区加载器",
    },
    "Forge": {
        "meta": "https://maven.minecraftforge.net/net/minecraftforge/forge/maven-metadata.xml",
        "entry": "META-INF/mods.toml",
        "desc": "经典加载器，生态庞大",
    },
    "NeoForge": {
        "meta": "https://maven.neoforge.net/net/neoforged/neoforge/maven-metadata.xml",
        "entry": "META-INF/neoforge.mods.toml",
        "desc": "Forge 分支，推荐新版本 MC 使用",
    },
    "Quilt": {
        "meta": "https://maven.quiltmc.org/repository/release/org/quiltmc/quilt-loader/maven-metadata.xml",
        "entry": "quilt.mod.json",
        "desc": "兼容 Fabric 的分支",
    },
    "Vanilla Data Pack": {
        "meta": "https://raw.githubusercontent.com/misode/mcmeta/1.21.4-summary/data/minecraft/tags/block/all.json",
        "entry": "pack.mcmeta",
        "desc": "无需加载器，放进存档数据包目录即可",
    },
}

LOADER_LABELS = {
    "Fabric": "Fabric",
    "Forge": "Forge",
    "NeoForge": "NeoForge",
    "Quilt": "Quilt",
    "Vanilla Data Pack": "原版数据包",
}
TYPE_LABELS = {
    "Mod": "模组",
    "Resource Pack": "资源包",
    "Function Pack": "函数包",
}


class LoaderPanel(QWidget):
    def __init__(self, loader="Fabric", ptype="Mod",
                 model_editor=None, function_editor=None, nbt_editor=None, log=None):
        super().__init__()
        self.loader = loader
        self.ptype = ptype
        self.model_editor = model_editor
        self.function_editor = function_editor
        self.nbt_editor = nbt_editor
        self.log = log or (lambda m: None)

        root = QVBoxLayout(self)
        box = QGroupBox("开始制作 - 联网下载并打包")
        fl = QFormLayout(box)

        self.l_loader = QLabel("")
        self.l_ptype = QLabel("")
        self.l_loader.setObjectName("hint")
        self.l_ptype.setObjectName("hint")
        self.e_mcver = QLineEdit("1.21.1")
        self.e_modver = QLineEdit("1.0.0")
        self.e_name = QLineEdit("MyMod")
        self.e_outdir = QLineEdit(os.path.join(os.getcwd(), "output"))
        b_dir = QPushButton("浏览...")
        b_dir.clicked.connect(self.pick_dir)
        dir_row = QHBoxLayout()
        dir_row.addWidget(self.e_outdir)
        dir_row.addWidget(b_dir)
        self.l_desc = QLabel("")
        self.l_desc.setObjectName("hint")
        self.l_desc.setWordWrap(True)

        for lab, w in [("加载器", self.l_loader), ("类型", self.l_ptype),
                       ("游戏版本", self.e_mcver), ("模组版本", self.e_modver),
                       ("项目名称", self.e_name), ("输出目录", dir_row),
                       ("说明", self.l_desc)]:
            if isinstance(w, QHBoxLayout):
                holder = QWidget(); holder.setLayout(w)
                fl.addRow(lab, holder)
            else:
                fl.addRow(lab, w)

        b_make = QPushButton("开始制作（下载 + 打包）")
        b_make.setObjectName("bigBtn")
        b_make.clicked.connect(self.start_make)
        fl.addRow(b_make)
        b_test = QPushButton("[测试中] 高级下载源 / 自定义打包项")
        b_test.clicked.connect(self.testing)
        fl.addRow(b_test)

        self.out = QPlainTextEdit()
        self.out.setReadOnly(True)
        self.out.setPlaceholderText("制作日志显示在这里")
        root.addWidget(box)
        root.addWidget(self.out)
        self._sync_info()

    def _sync_info(self):
        self.l_loader.setText(LOADER_LABELS[self.loader] + "（第 1 步已选，只读）")
        self.l_ptype.setText(TYPE_LABELS[self.ptype] + "（第 2 步已选，只读）")
        self.l_desc.setText(LOADERS[self.loader]["desc"] + "  ->  " + LOADERS[self.loader]["entry"])

    def pick_dir(self):
        d = QFileDialog.getExistingDirectory(self, "选择输出目录", self.e_outdir.text())
        if d:
            self.e_outdir.setText(d)

    @staticmethod
    def testing():
        QMessageBox.information(None, "测试中", "该功能标记为测试中，暂未启用。")

    def say(self, msg):
        self.out.appendPlainText(msg)
        self.out.verticalScrollBar().setValue(self.out.verticalScrollBar().maximum())
        QApplication.processEvents()
        self.log(msg)

    def download_meta(self):
        url = LOADERS[self.loader]["meta"]
        self.say("正在下载 " + LOADER_LABELS[self.loader] + " 元数据：" + url)
        try:
            req = Request(url, headers={"User-Agent": "MCModCompiler/1.0"})
            with urlopen(req, timeout=12) as r:
                data = r.read()
            self.say("完成：" + str(len(data)) + " 字节")
            return data, self.parse_latest(data)
        except Exception as e:
            self.say("下载失败：" + str(e) + " -> 仍会生成本地工程包")
            return None, ""

    @staticmethod
    def parse_latest(data):
        if not data:
            return ""
        try:
            vers = re.findall(r"<version>([^<]+)</version>", data.decode("utf-8", "ignore"))
            return vers[-1].strip() if vers else ""
        except Exception:
            return ""

    def entry_content(self, mcver, modver, name, latest):
        loader = self.loader
        if loader == "Fabric":
            return json.dumps({
                "schemaVersion": 1, "id": name.lower().replace(" ", "_"),
                "version": modver, "name": name,
                "description": "Generated by MC Mod Compiler",
                "environment": "*",
                "depends": {"minecraft": "~" + mcver,
                            "fabricloader": ">=" + (latest or "0.16.0")},
            }, ensure_ascii=False, indent=2)
        if loader == "Quilt":
            return json.dumps({
                "schema_version": 1,
                "quilt_loader": {"id": name.lower(), "version": modver,
                                 "metadata": {"name": name},
                                 "depends": [{"id": "minecraft", "versions": mcver}]},
            }, ensure_ascii=False, indent=2)
        if loader == "Vanilla Data Pack":
            return self.pack_mcmeta(name)
        modid = name.lower().replace(" ", "_")
        if loader == "Forge":
            return ('modLoader="javafml"\nloaderVersion="[47,)"\nlicense="MIT"\n\n'
                    '[[mods]]\nmodId="' + modid + '"\nversion="' + modver + '"\n'
                    'displayName="' + name + '"\ndescription="""Generated by MC Mod Compiler"""\n\n'
                    '[[dependencies.' + modid + ']]\nmodId="minecraft"\n'
                    'mandatory=true\nversionRange="[' + mcver + ',)"\n')
        return ('modLoader="javafml"\nloaderVersion="[1,)"\nlicense="MIT"\n\n'
                '[[mods]]\nmodId="' + modid + '"\nversion="' + modver + '"\n'
                'displayName="' + name + '"\ndescription="""Generated by MC Mod Compiler"""\n')

    @staticmethod
    def pack_mcmeta(name):
        return json.dumps({"pack": {"pack_format": 48,
                                    "description": name + " - MCModCompiler"}},
                          ensure_ascii=False, indent=2)

    def collect_files(self, mcver, modver, name, meta_bytes, latest):
        files = {}
        ns = name.lower().replace(" ", "_")
        if self.ptype == "Mod":
            files[LOADERS[self.loader]["entry"]] = self.entry_content(mcver, modver, name, latest)
        elif self.ptype == "Resource Pack":
            files["pack.mcmeta"] = self.pack_mcmeta(name)
            files["assets/" + ns + "/models/item/sample.json"] = json.dumps(
                {"parent": "minecraft:item/generated", "textures": {"layer0": ns + ":item/sample"}},
                ensure_ascii=False, indent=2)
        else:
            files["pack.mcmeta"] = self.pack_mcmeta(name)
            files["data/minecraft/tags/function/load.json"] = json.dumps(
                {"values": [ns + ":load"]}, ensure_ascii=False, indent=2)

        if meta_bytes:
            files["_downloaded/loader-metadata"] = meta_bytes.decode("utf-8", "ignore")
        for fn, body in (self.function_editor.functions.items() if self.function_editor else []):
            files["data/" + ns + "/function/" + fn + ".mcfunction"] = body
        files["models.json"] = json.dumps(
            {"models": self.model_editor.models if self.model_editor else {},
             "animation_frames": self.model_editor.frames if self.model_editor else []},
            ensure_ascii=False, indent=2)
        rules = self.nbt_editor.rules if self.nbt_editor else {}
        files["nbt_rules.json"] = json.dumps({
            "loader": self.loader, "project_type": self.ptype,
            "game_version": mcver, "resolved_loader_version": latest,
            "rules": rules, "tree": self._tree_dump(),
        }, ensure_ascii=False, indent=2)
        files["README.txt"] = (
            name + " - generated by MC Mod Compiler\n"
            "Time: " + datetime.now().strftime("%Y-%m-%d %H:%M:%S") + "\n"
            "Type: " + self.ptype + "  Loader: " + self.loader +
            "  Game: " + mcver + "  Version: " + modver + "\n"
            "Resolved loader version: " + (latest or "offline") + "\n\n"
            "For Minecraft mod learning and research only.\n")
        return files

    def _tree_dump(self):
        out = []
        t = self.nbt_editor.tree if self.nbt_editor else None
        if not t:
            return out
        def walk(item, prefix=""):
            for i in range(item.childCount()):
                ch = item.child(i)
                path = prefix + "/" + ch.text(0) if prefix else ch.text(0)
                out.append({"path": path, "value": ch.text(1),
                            "trigger": ch.text(2), "condition": ch.text(3)})
                walk(ch, path)
        walk(t.invisibleRootItem())
        return out

    def start_make(self):
        mcver = self.e_mcver.text().strip() or "1.21.1"
        modver = self.e_modver.text().strip() or "1.0.0"
        name = self.e_name.text().strip() or "MyMod"
        outdir = self.e_outdir.text().strip()
        self.out.clear()
        self.say("开始：" + name + " / " + TYPE_LABELS[self.ptype] + " / " +
                 LOADER_LABELS[self.loader] + " / MC " + mcver)
        try:
            meta_bytes, latest = self.download_meta()
            files = self.collect_files(mcver, modver, name, meta_bytes, latest)
            self.say("已生成 " + str(len(files)) + " 个文件")
            os.makedirs(outdir, exist_ok=True)
            zip_path = os.path.join(outdir, name + "_" + self.ptype.replace(" ", "") + "_" +
                                    self.loader.split()[0] + "_" + mcver + ".zip")
            with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
                for rel, content in files.items():
                    z.writestr(rel, content)
                    self.say("  + " + rel)
            self.say("完成：" + zip_path)
            QMessageBox.information(self, "制作完成", "已打包：\n" + zip_path)
        except Exception as e:
            self.say("已安全中断：" + str(e))
            QMessageBox.warning(self, "已安全中断", str(e))
