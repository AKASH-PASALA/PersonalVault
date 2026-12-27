import QtQuick
import QtQuick3D
import "../theme"

Item {
    id: root

    property real doorAngle: 0
    property real wheelAngle: 0
    property real lockBoltOffset: 0
    property real idleYaw: 0
    property real idlePitch: -6
    property real recoilX: 0
    property real chamberGlow: 0.25
    property bool isOpen: false

    signal openAnimationFinished()

    function playUnlockAnimation() {
        isOpen = true
        unlockSequence.restart()
    }

    function playErrorShake() {
        errorShakeAnim.restart()
    }

    function resetClosed() {
        isOpen = false
        unlockSequence.stop()
        closeAnim.restart()
    }

    // Smooth idle showcase float / tilt
    SequentialAnimation on idleYaw {
        loops: Animation.Infinite
        running: !root.isOpen && root.visible
        NumberAnimation { from: -8; to: 8; duration: 4800; easing.type: Easing.InOutSine }
        NumberAnimation { from: 8; to: -8; duration: 4800; easing.type: Easing.InOutSine }
    }

    // Choreographed precision unlock sequence: spin dial -> retract bolt -> swing hinged door
    SequentialAnimation {
        id: unlockSequence
        ParallelAnimation {
            NumberAnimation {
                target: root
                property: "wheelAngle"
                to: 180
                duration: 460
                easing.type: Easing.InOutCubic
            }
            NumberAnimation {
                target: root
                property: "lockBoltOffset"
                to: -22
                duration: 420
                easing.type: Easing.OutCubic
            }
        }
        ParallelAnimation {
            NumberAnimation {
                target: root
                property: "doorAngle"
                to: -64
                duration: 820
                easing.type: Easing.OutQuint
            }
            NumberAnimation {
                target: root
                property: "chamberGlow"
                to: 1.0
                duration: 600
                easing.type: Easing.OutCubic
            }
            NumberAnimation {
                target: root
                property: "idleYaw"
                to: -14
                duration: 750
                easing.type: Easing.OutCubic
            }
        }
        ScriptAction { script: root.openAnimationFinished() }
    }

    ParallelAnimation {
        id: closeAnim
        NumberAnimation { target: root; property: "doorAngle"; to: 0; duration: 420; easing.type: Easing.OutCubic }
        NumberAnimation { target: root; property: "wheelAngle"; to: 0; duration: 380; easing.type: Easing.OutCubic }
        NumberAnimation { target: root; property: "lockBoltOffset"; to: 0; duration: 320; easing.type: Easing.OutCubic }
        NumberAnimation { target: root; property: "chamberGlow"; to: 0.25; duration: 300 }
    }

    SequentialAnimation {
        id: errorShakeAnim
        NumberAnimation { target: root; property: "recoilX"; to: -10; duration: 55; easing.type: Easing.OutCubic }
        NumberAnimation { target: root; property: "recoilX"; to: 10; duration: 75; easing.type: Easing.InOutCubic }
        NumberAnimation { target: root; property: "recoilX"; to: -6; duration: 65; easing.type: Easing.InOutCubic }
        NumberAnimation { target: root; property: "recoilX"; to: 0; duration: 85; easing.type: Easing.OutCubic }
    }

    // Soft studio radial floor highlight behind 3D stage
    Rectangle {
        width: Math.min(parent.width, parent.height) * 0.78
        height: width
        radius: width / 2
        anchors.centerIn: parent
        opacity: 0.72
        gradient: Gradient {
            GradientStop { position: 0.0; color: "#FFFFFF" }
            GradientStop { position: 0.55; color: "#F7F4EE" }
            GradientStop { position: 1.0; color: "#00F4F1EA" }
        }
    }

    View3D {
        id: view3d
        anchors.fill: parent

        environment: SceneEnvironment {
            backgroundMode: SceneEnvironment.Transparent
            antialiasingMode: SceneEnvironment.MSAA
            antialiasingQuality: SceneEnvironment.High
        }

        PerspectiveCamera {
            position: Qt.vector3d(0, 22, 430)
            eulerRotation.x: -2
            fieldOfView: 36
        }

        // Bright luxury studio three-point lighting
        DirectionalLight {
            eulerRotation.x: -28
            eulerRotation.y: -26
            color: "#FFFDF8"
            brightness: 1.45
        }

        DirectionalLight {
            eulerRotation.x: 18
            eulerRotation.y: 145
            color: "#ECE9E2"
            brightness: 0.85
        }

        PointLight {
            position: Qt.vector3d(0, 140, 200)
            color: "#FFFFFF"
            brightness: 1.25
        }

        // Warm subtle chamber glow light revealed when door opens
        PointLight {
            position: Qt.vector3d(0, 0, 25)
            color: "#FFF4E0"
            brightness: 1.8 * root.chamberGlow
        }

        // ── Precision Machined Vault Assembly ────────────────────────────────
        Node {
            id: vaultAssembly
            position: Qt.vector3d(root.recoilX, 6, 0)
            eulerRotation.y: root.idleYaw
            eulerRotation.x: root.idlePitch

            // Soft floating shadow disc under vault
            Model {
                source: "#Cylinder"
                position: Qt.vector3d(0, -138, -20)
                scale: Qt.vector3d(1.75, 0.02, 1.0)
                materials: PrincipledMaterial {
                    baseColor: Qt.rgba(0.20, 0.18, 0.15, 0.12)
                    roughness: 1.0
                    metalness: 0.0
                    lighting: PrincipledMaterial.NoLighting
                }
            }

            // Outer cylindrical machined champagne-silver chassis
            Model {
                source: "#Cylinder"
                position: Qt.vector3d(0, 0, -48)
                eulerRotation.x: 90
                scale: Qt.vector3d(2.05, 0.96, 2.05)
                materials: PrincipledMaterial {
                    baseColor: "#CFCCC4"
                    metalness: 0.62
                    roughness: 0.30
                }
            }

            // Outer pearl chamfered rim ring
            Model {
                source: "#Cylinder"
                position: Qt.vector3d(0, 0, -4)
                eulerRotation.x: 90
                scale: Qt.vector3d(2.14, 0.12, 2.14)
                materials: PrincipledMaterial {
                    baseColor: "#E4E1DA"
                    metalness: 0.72
                    roughness: 0.22
                }
            }

            // Deep interior recessed chamber (visible as door opens)
            Model {
                source: "#Cylinder"
                position: Qt.vector3d(0, 0, -6)
                eulerRotation.x: 90
                scale: Qt.vector3d(1.78, 0.24, 1.78)
                materials: PrincipledMaterial {
                    baseColor: "#3A3732"
                    metalness: 0.25
                    roughness: 0.65
                }
            }

            // Interior luminous champagne core plate revealed inside chamber
            Model {
                source: "#Cylinder"
                position: Qt.vector3d(0, 0, -2)
                eulerRotation.x: 90
                scale: Qt.vector3d(1.42, 0.05, 1.42)
                materials: PrincipledMaterial {
                    baseColor: "#F6F3EC"
                    emissiveFactor: Qt.vector3d(0.42 * root.chamberGlow, 0.38 * root.chamberGlow, 0.32 * root.chamberGlow)
                    metalness: 0.15
                    roughness: 0.35
                }
            }

            // Interior precision anodized red accent ring inside chamber
            Model {
                source: "#Cylinder"
                position: Qt.vector3d(0, 0, 2)
                eulerRotation.x: 90
                scale: Qt.vector3d(0.54, 0.06, 0.54)
                materials: PrincipledMaterial {
                    baseColor: "#B3262D"
                    emissiveFactor: Qt.vector3d(0.32 * root.chamberGlow, 0.05 * root.chamberGlow, 0.06 * root.chamberGlow)
                    metalness: 0.4
                    roughness: 0.28
                }
            }

            // 12 radial chronograph index ticks along outer bezel
            Repeater3D {
                model: 12
                Node {
                    eulerRotation.z: index * 30
                    Model {
                        source: "#Cube"
                        position: Qt.vector3d(0, 99, 6)
                        scale: index % 3 === 0 ? Qt.vector3d(0.04, 0.11, 0.04) : Qt.vector3d(0.024, 0.065, 0.03)
                        materials: PrincipledMaterial {
                            baseColor: index === 0 ? "#B3262D" : "#8F8B82"
                            metalness: 0.55
                            roughness: 0.28
                        }
                    }
                }
            }

            // Left machined hinge barrels
            Model {
                source: "#Cylinder"
                position: Qt.vector3d(-102, 38, 12)
                scale: Qt.vector3d(0.11, 0.28, 0.11)
                materials: PrincipledMaterial {
                    baseColor: "#B5B2A8"
                    metalness: 0.85
                    roughness: 0.20
                }
            }
            Model {
                source: "#Cylinder"
                position: Qt.vector3d(-102, -38, 12)
                scale: Qt.vector3d(0.11, 0.28, 0.11)
                materials: PrincipledMaterial {
                    baseColor: "#B5B2A8"
                    metalness: 0.85
                    roughness: 0.20
                }
            }

            // ── Hinged Door Pivot (rotates open outward from left edge) ──────
            Node {
                id: doorHinge
                position: Qt.vector3d(-96, 0, 12)
                eulerRotation.y: root.doorAngle

                Node {
                    position: Qt.vector3d(96, 0, 0)

                    // Main pearl-titanium vault door disc
                    Model {
                        source: "#Cylinder"
                        eulerRotation.x: 90
                        scale: Qt.vector3d(1.86, 0.20, 1.86)
                        materials: PrincipledMaterial {
                            baseColor: "#ECE9E2"
                            metalness: 0.38
                            roughness: 0.26
                        }
                    }

                    // Recessed brushed champagne center dish
                    Model {
                        source: "#Cylinder"
                        position: Qt.vector3d(0, 0, 9)
                        eulerRotation.x: 90
                        scale: Qt.vector3d(1.38, 0.08, 1.38)
                        materials: PrincipledMaterial {
                            baseColor: "#D8D5CD"
                            metalness: 0.62
                            roughness: 0.28
                        }
                    }

                    // Subtle pearl inner ring face
                    Model {
                        source: "#Cylinder"
                        position: Qt.vector3d(0, 0, 13)
                        eulerRotation.x: 90
                        scale: Qt.vector3d(1.16, 0.05, 1.16)
                        materials: PrincipledMaterial {
                            baseColor: "#F6F4EE"
                            metalness: 0.22
                            roughness: 0.24
                        }
                    }

                    // Locking bolt bar on right side (retracts inward during unlock)
                    Model {
                        source: "#Cube"
                        position: Qt.vector3d(84 + root.lockBoltOffset, 0, 4)
                        scale: Qt.vector3d(0.28, 0.08, 0.08)
                        materials: PrincipledMaterial {
                            baseColor: "#B3262D"
                            metalness: 0.45
                            roughness: 0.26
                        }
                    }

                    // ── Rotating Three-Spoke Precision Handle Wheel ──────────
                    Node {
                        position: Qt.vector3d(0, 0, 22)
                        eulerRotation.z: root.wheelAngle

                        // Hub cylinder
                        Model {
                            source: "#Cylinder"
                            eulerRotation.x: 90
                            scale: Qt.vector3d(0.42, 0.16, 0.42)
                            materials: PrincipledMaterial {
                                baseColor: "#BDBAB2"
                                metalness: 0.85
                                roughness: 0.18
                            }
                        }

                        // Center pearl cap
                        Model {
                            source: "#Cylinder"
                            position: Qt.vector3d(0, 0, 7)
                            eulerRotation.x: 90
                            scale: Qt.vector3d(0.22, 0.06, 0.22)
                            materials: PrincipledMaterial {
                                baseColor: "#FAF8F4"
                                metalness: 0.20
                                roughness: 0.22
                            }
                        }

                        // Signature red anodized index pip on wheel hub
                        Model {
                            source: "#Sphere"
                            position: Qt.vector3d(0, 15, 9)
                            scale: Qt.vector3d(0.055, 0.055, 0.04)
                            materials: PrincipledMaterial {
                                baseColor: "#B3262D"
                                metalness: 0.35
                                roughness: 0.25
                            }
                        }

                        // Three sculpted radial metallic spokes
                        Repeater3D {
                            model: 3
                            Node {
                                eulerRotation.z: index * 120
                                Model {
                                    source: "#Cube"
                                    position: Qt.vector3d(0, 34, 2)
                                    scale: Qt.vector3d(0.11, 0.56, 0.075)
                                    materials: PrincipledMaterial {
                                        baseColor: "#C7C5BE"
                                        metalness: 0.88
                                        roughness: 0.20
                                    }
                                }
                                // Handle tip cap
                                Model {
                                    source: "#Sphere"
                                    position: Qt.vector3d(0, 62, 3)
                                    scale: Qt.vector3d(0.11, 0.11, 0.09)
                                    materials: PrincipledMaterial {
                                        baseColor: index === 0 ? "#B3262D" : "#9E9B92"
                                        metalness: 0.72
                                        roughness: 0.22
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
