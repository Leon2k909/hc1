// veridant_barye_bronze: a standalone module, the whole shader for Borealis.Vulkan (docs/reference/borealis-standalone-modules.md).
// HEADER: Description = "UV-mapped aged bronze retaining Rigsters sculpt normals";

#include "sbox/pass.slangh"

Mode( Forward );
Mode( Depth );
    #include "common/features.hlsl"

    #define S_SPECULAR 1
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
    #include "common/utils/Material.CommonInputs.hlsl"
    #include "common/pixel.hlsl"
    [shader( "pixel" )] float4 MainPs( PixelInput i ) : SV_Target0
    {
        Material m = Material::From(i);
        float3 color = g_tColor.Sample(TextureFiltering, i.vTextureCoords.xy).rgb;
        float luma = dot(color, float3(.2126, .7152, .0722));
        float wear = smoothstep(.025, .20, luma);
        m.Albedo = lerp(float3(.060, .082, .068), float3(.135, .112, .078), wear)
            * lerp(.70, 1.15, smoothstep(.005, .24, luma));
        m.Roughness = .72;
        m.Metalness = .38;
        m.Opacity = 1;
        return ShadingModelStandard::Shade(i, m);
    }

#endif // PS

