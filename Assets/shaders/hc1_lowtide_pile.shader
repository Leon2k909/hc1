// hc1_lowtide_pile: a standalone module, the whole shader for Borealis.Vulkan (docs/reference/borealis-standalone-modules.md).
// HEADER: Description = "Lowtide weathered harbour timber";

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
        float weather = .5 + .25*sin( p.x*.095 + p.y*.11 ) + .25*sin( p.z*.067 + p.y*.22 );
        float damp = 1 - smoothstep( -135, -72, p.z + (weather-.5)*10 );
        float tide = (1-smoothstep( -96, -52, p.z )) * smoothstep( -141, -130, p.z );
        m.Albedo *= lerp( .78, 1.08, weather ) * lerp( 1, .52, damp );
        m.Albedo *= lerp( float3(1, 1, 1), float3(.71, .77, .62), tide*.55 );
        m.Roughness = lerp( m.Roughness, .49, damp );
        m.Metalness = 0;
        m.Transmission = 0;
        return ShadingModelStandard::Shade( i, m );
    }

#endif // PS

