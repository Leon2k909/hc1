// forestbase_facade: a standalone module, the whole shader for Borealis.Vulkan (docs/reference/borealis-standalone-modules.md).
// HEADER: Description = "Forest Base scanned concrete facade, cool neutral mineral surface";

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
    [shader( "pixel" )] float4 MainPs(PixelInput i) : SV_Target0
    {
        Material m=Material::From(i);
        // Keep the scan's pore/chip detail while removing the beige base colour.
        float mineral=dot(m.Albedo,float3(.2126,.7152,.0722));
        m.Albedo=lerp(m.Albedo,mineral.xxx,.78);
        m.Metalness=0;
        m.Roughness=clamp(m.Roughness,.58,.96);
        m.Opacity=1;
        return ShadingModelStandard::Shade(i,m);
    }

#endif // PS

