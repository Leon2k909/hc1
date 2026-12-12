// hc1_lowtide_stone: a standalone module, the whole shader for Borealis.Vulkan (docs/reference/borealis-standalone-modules.md).
// HEADER: Description = "Lowtide worn tidal cobbles";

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
    #include "common/utils/Material.CommonInputs.hlsl"
    #include "common/pixel.hlsl"
    [shader( "pixel" )] float4 MainPs( PixelInput i ) : SV_Target0
    {
        Material m = Material::From( i );
        float3 p = m.WorldPosition;
        float patina = .5 + .25*sin( p.x*.091 + p.y*.067 ) + .25*sin( p.x*.033 - p.y*.117 );
        float wet = 1 - smoothstep( -136, -125, p.z + (patina-.5)*3 );
        m.Albedo *= lerp( .78, 1.05, patina ) * lerp( 1, .48, wet );
        m.Normal = normalize( lerp( normalize( i.vNormalWs ), m.Normal, .45 ) );
        m.Roughness = lerp( .78, .36, wet );
        m.Metalness = 0;
        m.Transmission = 0;
        return ShadingModelStandard::Shade( i, m );
    }

#endif // PS

