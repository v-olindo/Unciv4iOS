package com.unciv.ui.screens.worldscreen.worldmap.map3d.models

/** What units are made of. Written by tools/models3d/matter.py, which says what the numbers mean. */
internal object Matter {
    /** Four numbers for each: roughness; its pattern, + 16 for metal; repetitions; strength of its relief in hundredths + that of its depths */
    val TABLE = floatArrayOf(
        0.94f, 0f, 1.0f, 55.3f,   // 0 wool
        0.82f, 0f, 1.45f, 40.22f,   // 1 linen
        0.48f, 8f, 1.0f, 0.0f,   // 2 skin
        0.56f, 1f, 1.0f, 75.55f,   // 3 leather
        0.72f, 7f, 1.0f, 55.34f,   // 4 wood
        0.36f, 18f, 0.8f, 34.14f,   // 5 bronze
        0.5f, 18f, 1.3f, 60.4f,   // 6 iron
        0.3f, 18f, 0.8f, 35.15f,   // 7 steel
        0.26f, 18f, 0.8f, 30.12f,   // 8 gold
        0.44f, 21f, 1.0f, 110.95f,   // 9 mail
        0.38f, 22f, 1.0f, 100.85f,   // 10 lames
        0.4f, 6f, 1.0f, 100.85f,   // 11 lacquer
        0.86f, 3f, 1.0f, 110.85f,   // 12 fur
        0.88f, 4f, 1.0f, 110.8f,   // 13 quilt
        0.78f, 1f, 0.6f, 35.3f,   // 14 stone
        0.46f, 1f, 0.5f, 10.12f,   // 15 paint
    )
}
