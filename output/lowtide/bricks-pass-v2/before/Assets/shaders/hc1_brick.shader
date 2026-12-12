// hc1_brick: a standalone module, the whole shader for Borealis.Vulkan (docs/reference/borealis-standalone-modules.md).
// HEADER: Description = "Lowtide brick: repeat the generated scan between mortar boundaries";

#include "sbox/pass.slangh"

Mode( Forward );
Mode( Depth, S_MODE_DEPTH );
Mode( ToolsShadingComplexity, "tools_shading_complexity.shader" );
    #include "common/features.hlsl"

    #include "common/shared.hlsl"

struct VertexInput
{
    #include "common/vertexinput.hlsl"
};
struct PixelInput
{
    #include "common/pixelinput.hlsl"
};
#if ( PROGRAM == VFX_PROGRAM_VS )
    #include "common/vertex.hlsl"
    [shader( "vertex" )] PixelInput MainVs( VertexInput input ) { return FinalizeVertex( ProcessVertex( input ) ); }

#endif // VS

#if ( PROGRAM == VFX_PROGRAM_PS )
    #include "common/utils/Material.CommonInputs.hlsl"
    #include "common/pixel.hlsl"
    float4 g_vBrickRegion < Default4( 0, 0, 1, 1 ); UiGroup( "Brick" ); >;
    float2 g_vBrickScale < Default2( 1, 1 ); UiGroup( "Brick" ); >;

    [shader( "pixel" )] float4 MainPs( PixelInput input ) : SV_Target0
    {
        // The generated albedo remains unchanged. Repeat an interior region whose top/bottom meet in bed joints;
        // this avoids joining two cut brick faces or doubling the border mortar at the scan's outer edges.
        input.vTextureCoords.xy = g_vBrickRegion.xy + frac( input.vTextureCoords.xy * g_vBrickScale ) * g_vBrickRegion.zw;
        Material material = Material::From( input );
        return ShadingModelStandard::Shade( input, material );
    }

#endif // PS

