// hc1_lowtide_enamel: a standalone module, the whole shader for Borealis.Vulkan (docs/reference/borealis-standalone-modules.md).
// HEADER: Description = "Lowtide aged cast-iron window enamel";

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
    [shader( "vertex" )] PixelInput MainVs( VertexInput i ) { return FinalizeVertex( ProcessVertex( i ) ); }

#endif // VS

#if ( PROGRAM == VFX_PROGRAM_PS )
    #define CUSTOM_TEXTURE_FILTERING 1
    SamplerState TextureFiltering < Filter( ANISOTROPIC ); MaxAniso( 8 ); AddressU( WRAP ); AddressV( WRAP ); >;
    #include "common/utils/Material.CommonInputs.hlsl"
    #include "common/pixel.hlsl"
    float3 g_vEnamelTint < Default3( .065, .115, .082 ); UiType( Color ); >;
    float g_flEnamelScale < Default( 5.08 ); Range( .25, 16 ); >;

    [shader( "pixel" )] float4 MainPs( PixelInput i ) : SV_Target0
    {
        i.vTextureCoords.xy *= g_flEnamelScale;
        Material m = Material::From( i );
        // The same neutral scan tints both paint colours. Normalizing its
        // reflectance preserves the authored hue without washing out the wear.
        m.Albedo *= g_vEnamelTint / .285;
        m.Metalness = 0;
        m.Transmission = 0;
        return ShadingModelStandard::Shade( i, m );
    }

#endif // PS

