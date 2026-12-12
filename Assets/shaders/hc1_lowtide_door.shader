// hc1_lowtide_door: a standalone module, the whole shader for Borealis.Vulkan (docs/reference/borealis-standalone-modules.md).
// HEADER: Description = "Lowtide loading doors: generated painted vertical timber at its real board scale";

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
    float4 g_vDoorRegion < Default4( 0, 0, 1, 1 ); UiGroup( "Door" ); >;
    float2 g_vDoorScale < Default2( 1, 1 ); UiGroup( "Door" ); >;

    [shader( "pixel" )] float4 MainPs( PixelInput input ) : SV_Target0
    {
        // Repeat between complete board grooves. All maps share this region;
        // the generated albedo stays at its original resolution in the atlas.
        input.vTextureCoords.xy = g_vDoorRegion.xy + frac( input.vTextureCoords.xy * g_vDoorScale ) * g_vDoorRegion.zw;
        Material material = Material::From( input );
        return ShadingModelStandard::Shade( input, material );
    }

#endif // PS

