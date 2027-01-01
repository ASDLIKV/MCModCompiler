# -*- coding: utf-8 -*-
"""Real 3D voxel canvas built on PySide6 Qt3D.

Placement uses a camera ray, never the render grid. The "distance" value
slides the landing point along the view axis away from the ground plane,
so blocks can be placed in mid-air for real 3D shapes.

Block size is fixed to exactly one grid unit (one Minecraft-style pixel),
so no size control is exposed. Clear mode deletes the block under the ray.
"""
import math
from PySide6.QtCore import Qt, QEvent, QTimer
from PySide6.QtGui import QVector3D, QColor
from PySide6.QtWidgets import QWidget, QVBoxLayout

from PySide6.Qt3DCore import Qt3DCore
from PySide6.Qt3DRender import Qt3DRender
from PySide6.Qt3DExtras import Qt3DExtras

BASE_SPAN = 10.0
INIT_RADIUS = 16.0
INIT_AZIM = 35.0
INIT_ELEV = 28.0
MAX_BLOCKS = 512
FOV = 45.0


def _vadd(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _vsub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _vscale(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def _vcross(a, b):
    return (a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def _vnorm(a):
    d = math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2)
    return (0.0, 0.0, 0.0) if d < 1e-9 else (a[0] / d, a[1] / d, a[2] / d)


class VoxelView(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("vs3DView")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.window3d = Qt3DExtras.Qt3DWindow()
        self.container = QWidget.createWindowContainer(self.window3d)
        lay.addWidget(self.container)

        self.root = Qt3DCore.QEntity()
        self.window3d.setRootEntity(self.root)
        self.camera = self.window3d.camera()
        self.camera.lens().setPerspectiveProjection(FOV, 16.0 / 9.0, 0.1, 1000.0)

        try:
            self.window3d.defaultFrameGraph().setClearColor(QColor("#0A0A0E"))
        except Exception:
            pass
        try:
            rs = self.window3d.renderSettings()
            if rs is not None:
                rs.setRenderPolicy(Qt3DRender.QRenderSettings.OnDemand)
        except Exception:
            pass

        self.center = QVector3D(0, 0, 0)
        self.radius = INIT_RADIUS
        self.azim = INIT_AZIM
        self.elev = INIT_ELEV
        self.resolution = 8
        self.distance = 0
        self.brush = QColor.fromHsv(200, 200, 255)
        self.blocks = []
        self.block_entities = []
        self.grid_entities = []
        self.cage_entities = []
        self._materials = {}
        self._meshes_by_size = {}
        self._drag = None
        self._cam_pending = False
        self._cam_pos = (0.0, 0.0, 0.0)
        self._hover_cell = None
        self._cage_on = False
        self._delete_mode = False

        self._build_scene()
        self._rebuild_grid()
        self.apply_camera()
        self.window3d.installEventFilter(self)

    def _build_scene(self):
        light_entity = Qt3DCore.QEntity(self.root)
        light = Qt3DRender.QPointLight(light_entity)
        light.setIntensity(1400.0)
        ltr = Qt3DCore.QTransform(light_entity)
        ltr.setTranslation(QVector3D(8, 14, 8))
        light_entity.addComponent(light)
        light_entity.addComponent(ltr)

        # No QPlaneMesh ground: a single-sided plane is the white wall that
        # only shows from one side of certain camera angles.
        self._white = Qt3DExtras.QPhongMaterial()
        self._white.setDiffuse(QColor("#F2F2F2"))
        self._white.setAmbient(QColor("#E8E8E8"))

        self._mesh_grid_x = Qt3DExtras.QCuboidMesh()
        self._mesh_grid_z = Qt3DExtras.QCuboidMesh()
        self._set_extent(self._mesh_grid_x, BASE_SPAN, 0.02, 0.03)
        self._set_extent(self._mesh_grid_z, 0.03, 0.02, BASE_SPAN)

        self._mesh_cage_x = Qt3DExtras.QCuboidMesh()
        self._mesh_cage_z = Qt3DExtras.QCuboidMesh()
        self._mesh_cage_p = Qt3DExtras.QCuboidMesh()
        self._cage_tr = []
        self._build_cage()
        self._sync_cage_meshes()

    @staticmethod
    def _set_extent(mesh, x, y, z):
        mesh.setXExtent(x)
        mesh.setYExtent(y)
        mesh.setZExtent(z)

    def _pixel(self):
        """One block is exactly one grid unit, like one MC model pixel."""
        return self.grid_step()

    def _block_mesh(self, size):
        key = round(float(size), 3)
        m = self._meshes_by_size.get(key)
        if m is None:
            m = Qt3DExtras.QCuboidMesh()
            self._set_extent(m, size, size, size)
            self._meshes_by_size[key] = m
        return m

    def _rebuild_grid(self):
        for e in self.grid_entities:
            e.setParent(None)
            e.deleteLater()
        self.grid_entities.clear()
        n = self.resolution
        step = self.grid_step()
        for i in range(n + 1):
            off = -BASE_SPAN / 2 + i * step
            for mesh, axis in ((self._mesh_grid_x, "x"), (self._mesh_grid_z, "z")):
                e = Qt3DCore.QEntity(self.root)
                tr = Qt3DCore.QTransform(e)
                if axis == "x":
                    tr.setTranslation(QVector3D(0, 0.015, off))
                else:
                    tr.setTranslation(QVector3D(off, 0.015, 0))
                e.addComponent(mesh)
                e.addComponent(tr)
                e.addComponent(self._white)
                self.grid_entities.append(e)

    def _build_cage(self):
        # 4 ground lines each direction, 4 top lines each direction,
        # 16 vertical pillars = a 3x3x1 white solid wire cage.
        for _ in range(8):
            e = Qt3DCore.QEntity(self.root)
            tr = Qt3DCore.QTransform(e)
            e.addComponent(self._mesh_cage_x)
            e.addComponent(tr)
            e.addComponent(self._white)
            self.cage_entities.append(e)
            self._cage_tr.append(tr)
        for _ in range(8):
            e = Qt3DCore.QEntity(self.root)
            tr = Qt3DCore.QTransform(e)
            e.addComponent(self._mesh_cage_z)
            e.addComponent(tr)
            e.addComponent(self._white)
            self.cage_entities.append(e)
            self._cage_tr.append(tr)
        for _ in range(16):
            e = Qt3DCore.QEntity(self.root)
            tr = Qt3DCore.QTransform(e)
            e.addComponent(self._mesh_cage_p)
            e.addComponent(tr)
            e.addComponent(self._white)
            self.cage_entities.append(e)
            self._cage_tr.append(tr)
        self._set_cage_visible(False)

    def _sync_cage_meshes(self):
        step = self.grid_step()
        self._set_extent(self._mesh_cage_x, 3 * step, 0.025, 0.03)
        self._set_extent(self._mesh_cage_z, 0.03, 0.025, 3 * step)
        self._set_extent(self._mesh_cage_p, 0.03, step, 0.03)

    def _set_cage_visible(self, on):
        if self._cage_on == on:
            return
        self._cage_on = on
        for e in self.cage_entities:
            e.setEnabled(on)

    def _move_cage(self, gx, gy, gz):
        step = self.grid_step()
        cx = -BASE_SPAN / 2 + (gx + 0.5) * step
        cy = gy * step
        cz = -BASE_SPAN / 2 + (gz + 0.5) * step
        k = 0
        offs = (-1.5, -0.5, 0.5, 1.5)
        for y in (cy + 0.03, cy + step + 0.03):
            for o in offs:
                self._cage_tr[k].setTranslation(QVector3D(cx, y, cz + o * step))
                k += 1
        for y in (cy + 0.03, cy + step + 0.03):
            for o in offs:
                self._cage_tr[k].setTranslation(QVector3D(cx + o * step, y, cz))
                k += 1
        for ox in offs:
            for oz in offs:
                self._cage_tr[k].setTranslation(
                    QVector3D(cx + ox * step, cy + step / 2, cz + oz * step))
                k += 1
        self._set_cage_visible(True)
        self._request_update()

    def _material(self, color):
        key = QColor(color).name()
        m = self._materials.get(key)
        if m is None:
            m = Qt3DExtras.QPhongMaterial()
            m.setDiffuse(QColor(color))
            m.setAmbient(QColor(color).darker(180))
            self._materials[key] = m
        return m

    def apply_camera(self):
        a = math.radians(self.azim)
        e = math.radians(self.elev)
        x = self.center.x() + self.radius * math.cos(e) * math.sin(a)
        y = self.center.y() + self.radius * math.sin(e)
        z = self.center.z() + self.radius * math.cos(e) * math.cos(a)
        self._cam_pos = (x, y, z)
        self.camera.setPosition(QVector3D(x, y, z))
        self.camera.setViewCenter(self.center)
        self.camera.setUpVector(QVector3D(0, 1, 0))
        self._request_update()

    def _request_update(self):
        try:
            self.window3d.requestUpdate()
        except Exception:
            pass

    def _schedule_camera(self):
        if self._cam_pending:
            return
        self._cam_pending = True
        QTimer.singleShot(0, self._flush_camera)

    def _flush_camera(self):
        self._cam_pending = False
        self.apply_camera()

    def reset_view(self):
        self.radius = INIT_RADIUS
        self.azim = INIT_AZIM
        self.elev = INIT_ELEV
        self.apply_camera()

    def _ray(self, px, py):
        w = max(1, self.window3d.width())
        h = max(1, self.window3d.height())
        nx = 2.0 * px / w - 1.0
        ny = 1.0 - 2.0 * py / h
        t = math.tan(math.radians(FOV) / 2.0)
        aspect = w / h
        cp = self._cam_pos
        forward = _vnorm(_vsub((self.center.x(), self.center.y(), self.center.z()), cp))
        right = _vnorm(_vcross(forward, (0.0, 1.0, 0.0)))
        up = _vcross(right, forward)
        d = _vnorm(_vadd(forward, _vadd(_vscale(right, nx * t * aspect),
                                        _vscale(up, ny * t))))
        return cp, d

    def _ray_cell(self, px, py):
        """Ground hit + view-axis distance -> snapped 3D grid cell."""
        cp, d = self._ray(px, py)
        if d[1] >= -1e-6:
            return None
        s = -cp[1] / d[1]
        if s <= 0:
            return None
        p0 = (cp[0] + d[0] * s, 0.0, cp[2] + d[2] * s)
        # Slide ALONG the view axis away from the plane (towards the camera);
        # d=0 sits on the plane, larger values lift the landing point into air.
        step = self.grid_step()
        push = self.distance * step
        p = (p0[0] - d[0] * push, p0[1] - d[1] * push, p0[2] - d[2] * push)
        n = self.resolution
        gx = int(math.floor((p[0] + BASE_SPAN / 2) / step))
        gy = int(math.floor(p[1] / step))
        gz = int(math.floor((p[2] + BASE_SPAN / 2) / step))
        if gx < 0 or gz < 0 or gx >= n or gz >= n or gy < 0 or gy >= n:
            return None
        return gx, gy, gz

    def _hover(self, px, py):
        cell = self._ray_cell(px, py)
        self._hover_cell = cell
        if cell is None:
            self._set_cage_visible(False)
            self._request_update()
        else:
            self._move_cage(*cell)

    def eventFilter(self, obj, ev):
        if obj is self.window3d:
            t = ev.type()
            if t == QEvent.MouseButtonPress and ev.button() == Qt.RightButton:
                self._drag = (ev.position().x(), ev.position().y())
                return True
            if t == QEvent.MouseMove:
                p = ev.position()
                if self._drag is not None:
                    dx = p.x() - self._drag[0]
                    dy = p.y() - self._drag[1]
                    self._drag = (p.x(), p.y())
                    self.azim -= dx * 0.4
                    self.elev = max(-80.0, min(80.0, self.elev + dy * 0.3))
                    self._schedule_camera()
                else:
                    self._hover(p.x(), p.y())
                return True
            if t == QEvent.MouseButtonRelease and ev.button() == Qt.RightButton:
                self._drag = None
                return True
            if t == QEvent.MouseButtonPress and ev.button() == Qt.LeftButton:
                p = ev.position()
                if self._delete_mode:
                    self.delete_at_ray(p.x(), p.y())
                else:
                    cell = self._ray_cell(p.x(), p.y())
                    self._hover_cell = cell
                    if cell is not None:
                        self._move_cage(*cell)
                        self.place_at(*cell)
                return True
            if t == QEvent.Wheel:
                self.radius = max(4.0, min(60.0,
                    self.radius * (1.0 - ev.angleDelta().y() * 0.001)))
                self._schedule_camera()
                return True
        return super().eventFilter(obj, ev)

    def set_resolution(self, n):
        v = max(2, min(24, int(n)))
        if v != self.resolution:
            self.resolution = v
            self._rebuild_grid()
            self._sync_cage_meshes()
            if self._hover_cell is not None:
                cell = tuple(min(c, v - 1) for c in self._hover_cell)
                self._hover_cell = cell
                self._move_cage(*cell)

    def set_distance(self, v):
        self.distance = max(0, min(24, int(v)))
        self._request_update()

    def set_brush(self, color):
        # Only affects blocks placed from now on.
        self.brush = QColor(color)

    def set_delete_mode(self, on):
        self._delete_mode = bool(on)

    def grid_step(self):
        return BASE_SPAN / self.resolution

    def pixel_size(self):
        return self._pixel()

    def _cell_center(self, gx, gy, gz, size):
        step = self.grid_step()
        return (-BASE_SPAN / 2 + (gx + 0.5) * step,
                (gy + 0.5) * step,
                -BASE_SPAN / 2 + (gz + 0.5) * step)

    def place_at(self, gx, gy, gz):
        if len(self.blocks) >= MAX_BLOCKS:
            return
        if any(b["x"] == gx and b["y"] == gy and b["z"] == gz
               for b in self.blocks):
            return
        self.add_block(gx, gy, gz, self.brush, self._pixel())

    def add_block(self, gx, gy, gz, color, size=None):
        if size is None:
            size = self._pixel()
        size = float(size)
        x, y, z = self._cell_center(gx, gy, gz, size)
        e = Qt3DCore.QEntity(self.root)
        tr = Qt3DCore.QTransform(e)
        tr.setTranslation(QVector3D(x, y, z))
        e.addComponent(self._block_mesh(size))
        e.addComponent(tr)
        e.addComponent(self._material(color))
        self.block_entities.append(e)
        self.blocks.append({
            "x": gx, "y": gy, "z": gz,
            "color": QColor(color).name(), "size": round(size, 3),
        })
        self._request_update()

    def _ray_aabb(self, cp, d, center, half):
        tmin, tmax = -1e30, 1e30
        for i in range(3):
            if abs(d[i]) < 1e-9:
                if cp[i] < center[i] - half or cp[i] > center[i] + half:
                    return None
            else:
                t1 = (center[i] - half - cp[i]) / d[i]
                t2 = (center[i] + half - cp[i]) / d[i]
                tmin = max(tmin, min(t1, t2))
                tmax = min(tmax, max(t1, t2))
                if tmax < tmin:
                    return None
        return tmin if tmax > 0 and tmin > 0 else (tmax if tmax > 0 else None)

    def delete_at_ray(self, px, py):
        cp, d = self._ray(px, py)
        best, best_t = None, None
        for i, b in enumerate(self.blocks):
            c = self._cell_center(b["x"], b["y"], b["z"], b["size"])
            t = self._ray_aabb(cp, d, c, b["size"] / 2.0)
            if t is not None and (best_t is None or t < best_t):
                best, best_t = i, t
        if best is None:
            return
        e = self.block_entities.pop(best)
        e.setParent(None)
        e.deleteLater()
        self.blocks.pop(best)
        self._request_update()

    def clear_blocks(self):
        for e in self.block_entities:
            e.setParent(None)
            e.deleteLater()
        self.block_entities.clear()
        self.blocks.clear()
        self._request_update()
