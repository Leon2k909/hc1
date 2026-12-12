// forestbase_shore: a standalone module, the whole shader for Borealis.Vulkan (docs/reference/borealis-standalone-modules.md).
// HEADER: Description = "Forest Base scanned mineral shore with a waterline wetness band";

#include "sbox/pass.slangh"

Mode( Forward );
Mode( Depth, S_MODE_DEPTH );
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
    [shader( "vertex" )] PixelInput MainVs(VertexInput i) { return FinalizeVertex(ProcessVertex(i)); }

#endif // VS

#if ( PROGRAM == VFX_PROGRAM_PS )
    #include "common/utils/Material.CommonInputs.hlsl"
    #include "common/pixel.hlsl"
    float ShoreSoil < Default(0); Range(0,1); UiGroup("Shore"); >;
    [shader( "pixel" )] float4 MainPs(PixelInput i) : SV_Target0
    {
        Material m=Material::From(i);
        float wet=1-smoothstep(-252,-205,m.WorldPosition.z);
        float3 dryTint=lerp(float3(.68,.73,.71),float3(.58,.65,.52),ShoreSoil);
        float3 wetTint=lerp(float3(.38,.45,.46),float3(.31,.38,.30),ShoreSoil);
        m.Albedo*=lerp(dryTint,wetTint,wet);
        m.Roughness=clamp(lerp(m.Roughness,.30,wet*.75),.30,.94);
        m.Metalness=0;
        m.Opacity=1;
        return ShadingModelStandard::Shade(i,m);
    }

#endif // PS

