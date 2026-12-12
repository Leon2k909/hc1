// hc1_lowtide_structure_v2: a standalone module, the whole shader for Borealis.Vulkan (docs/reference/borealis-standalone-modules.md).
// HEADER: Description = "Lowtide solid timber and aged cast iron";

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
    // Opaque RGB mips preserve the unmodified non-power-of-two generated scan.
    #define AlphaWeighted( color, opacity ) Box( color )
    #include "common/utils/Material.CommonInputs.hlsl"
    #undef AlphaWeighted
    #include "common/pixel.hlsl"
    float3 g_vStructureTint < Default3( 1, 1, 1 ); UiType( Color ); >;
    float2 g_vStructureUvScale < Default2( 1, 1 ); >;
    float g_flStructureRoughnessScale < Default( 1 ); Range( 0, 2 ); >;
    float g_flStructureRoughnessFloor < Default( .55 ); Range( 0, 1 ); >;

    [shader( "pixel" )] float4 MainPs( PixelInput i ) : SV_Target0
    {
        i.vTextureCoords.xy *= g_vStructureUvScale;
        Material m = Material::From( i );
        m.Albedo *= g_vStructureTint;
        m.Roughness = saturate( max( m.Roughness * g_flStructureRoughnessScale, g_flStructureRoughnessFloor ) );
        m.Metalness = 0;
        m.Transmission = 0;
        return ShadingModelStandard::Shade( i, m );
    }

#endif // PS

