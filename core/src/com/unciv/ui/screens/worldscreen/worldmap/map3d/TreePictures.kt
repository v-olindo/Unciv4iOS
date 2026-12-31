package com.unciv.ui.screens.worldscreen.worldmap.map3d

/** Written by tools/terrain3d/make_trees.py together with Trees.png: what is where in it */
internal object TreePictures {
    const val CELL = 128
    const val COLUMNS = 8
    const val STRIDE = 7
    /** For each picture: how much of the world is as wide as it, where the foot of the trunk is, from its left and lower edge, and the part that is not empty: left, top, right, bottom, in pixels */
    val VALUES = floatArrayOf(
        1.0950f, 0.5100f, 0.1800f, 0f, 4f, 124f, 126f, // broadleaf
        1.2938f, 0.5377f, 0.2845f, 0f, 8f, 124f, 120f, // broadleaf
        1.0290f, 0.4876f, 0.1443f, 8f, 4f, 120f, 124f, // broadleaf
        1.0845f, 0.4861f, 0.2441f, 0f, 4f, 124f, 124f, // broadleaf
        1.1069f, 0.4969f, 0.2568f, 0f, 6f, 128f, 122f, // broadleaf
        1.0166f, 0.5367f, 0.1531f, 4f, 2f, 124f, 126f, // broadleaf
        1.0933f, 0.4419f, 0.0960f, 4f, 8f, 128f, 120f, // giant
        0.9689f, 0.5081f, 0.0595f, 4f, 4f, 124f, 126f, // giant
        1.0882f, 0.5359f, 0.3007f, 16f, 2f, 108f, 126f, // conifer
        1.1249f, 0.4787f, 0.3551f, 12f, 2f, 116f, 126f, // conifer
        1.0338f, 0.4842f, 0.2109f, 20f, 2f, 108f, 126f, // conifer
        0.9538f, 0.5055f, 0.2997f, 16f, 2f, 112f, 126f, // conifer
        1.0179f, 0.4840f, 0.1317f, 24f, 2f, 104f, 124f, // poplar
        1.0551f, 0.5132f, 0.1409f, 20f, 4f, 108f, 126f, // poplar
        1.1243f, 0.5048f, 0.2005f, 0f, 16f, 128f, 112f, // lone
        1.0337f, 0.4874f, 0.2176f, 4f, 2f, 124f, 126f, // lone
        0.8357f, 0.3481f, 0.0661f, 0f, 4f, 128f, 124f, // palm
        0.9264f, 0.6299f, 0.1133f, 0f, 10f, 128f, 118f, // palm
        0.8731f, 0.4087f, 0.0875f, 0f, 8f, 128f, 122f, // palm
        0.8954f, 0.5205f, 0.0876f, 0f, 8f, 128f, 120f, // palm
        1.0415f, 0.4616f, 0.1524f, 0f, 16f, 128f, 112f, // acacia
        0.8780f, 0.4886f, 0.1260f, 0f, 12f, 128f, 118f, // acacia
        0.9798f, 0.4458f, 0.0917f, 0f, 8f, 128f, 120f, // umbrella
        0.9950f, 0.4459f, 0.0933f, 0f, 8f, 124f, 120f, // umbrella
        0.7781f, 0.4561f, 0.3332f, 4f, 4f, 128f, 124f, // bush
        0.7230f, 0.5316f, 0.2761f, 0f, 4f, 124f, 124f, // bush
        1.1182f, 0.5132f, 0.3769f, 0f, 20f, 128f, 108f, // bush
        1.0800f, 0.5281f, 0.1494f, 0f, 6f, 128f, 122f, // broadleaf
        1.2793f, 0.4396f, 0.2622f, 0f, 10f, 124f, 118f, // broadleaf
        1.0488f, 0.4712f, 0.1575f, 0f, 4f, 128f, 124f, // broadleaf
        1.0934f, 0.4919f, 0.3111f, 8f, 2f, 120f, 126f, // broadleaf
        1.1187f, 0.5215f, 0.2352f, 4f, 4f, 124f, 124f, // broadleaf
    )
}
