// HC1 stone window. The glass, curtains and room have separate UV transforms.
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
[shader( "vertex" )] PixelInput MainVs( VertexInput v )
{
    return FinalizeVertex( ProcessVertex( v ) );
}
#endif

#if ( PROGRAM == VFX_PROGRAM_PS )
#include "common/utils/Material.CommonInputs.hlsl"
#include "common/pixel.hlsl"

CreateInputTexture2D( TextureColorA, Srgb, 8, "", "_color", "Glass", Default3( 1, 1, 1 ) );
CreateInputTexture2D( TextureMaskA, Linear, 8, "", "_mask", "Glass", Default( 1 ) );
CreateInputTexture2D( TextureNormalA, Linear, 8, "NormalizeNormals", "_normal", "Glass", Default3( .5, .5, 1 ) );
CreateInputTexture2D( TextureRoughnessA, Linear, 8, "", "_rough", "Glass", Default( .2 ) );
CreateInputTexture2D( TextureAmbientOcclusionA, Linear, 8, "", "_ao", "Glass", Default( 1 ) );
CreateInputTexture2D( TextureColorB, Srgb, 8, "", "_color", "Curtains", Default3( 1, 1, 1 ) );
CreateInputTexture2D( TextureMaskB, Linear, 8, "", "_mask", "Curtains", Default( 1 ) );
CreateInputTexture2D( TextureColorC, Srgb, 8, "", "_color", "Interior", Default3( 0, 0, 0 ) );

Texture2D g_tColorA < Channel( RGB, Box( TextureColorA ), Srgb ); Channel( A, Box( TextureMaskA ), Linear ); OutputFormat( BC7 ); SrgbRead( true ); >;
Texture2D g_tColorB < Channel( RGB, Box( TextureColorB ), Srgb ); Channel( A, Box( TextureMaskB ), Linear ); OutputFormat( BC7 ); SrgbRead( true ); >;
Texture2D g_tColorC < Channel( RGB, Box( TextureColorC ), Srgb ); OutputFormat( BC7 ); SrgbRead( true ); >;
Texture2D g_tGlassData < Channel( RG, Box( TextureNormalA ), Linear ); Channel( B, Box( TextureRoughnessA ), Linear ); Channel( A, Box( TextureAmbientOcclusionA ), Linear ); OutputFormat( BC7 ); SrgbRead( false ); >;
SamplerState WindowSampler < Filter( ANISOTROPIC ); MaxAniso( 8 ); AddressU( WRAP ); AddressV( WRAP ); >;

float2 g_vTexCoordScale0 < Default2( 1, 1 ); >;
float2 g_vTexCoordScale1 < Default2( 1, 1 ); >;
float2 g_vTexCoordScale2 < Default2( 1, 1 ); >;
float2 g_vTexCoordOffset0 < Default2( 0, 0 ); >;
float2 g_vTexCoordOffset1 < Default2( 0, 0 ); >;
float2 g_vTexCoordOffset2 < Default2( 0, 0 ); >;
float g_flFace0Displacement < Default( 0 ); >;
float g_flFace1Displacement < Default( 0 ); >;
float g_flFace2Displacement < Default( 0 ); >;
float g_flMetalnessA < Default( 1 ); >;
float g_flMetalnessB < Default( 0 ); >;
float g_flMetalnessC < Default( 0 ); >;
float g_flMaterial2EmissiveLevel < Default( 0 ); >;
float4 g_vColorTint < UiType( Color ); Default4( 1, 1, 1, 1 ); >;

// Convert an offset along the view ray to UVs using the actual window's UV density.
float2 WindowRay( float3 position, float3 n, float2 uv )
{
    float3 view = normalize( g_vCameraPositionWs - position );
    float3 px = ddx( position ), py = ddy( position );
    float3 a = cross( py, n ), b = cross( n, px );
    float det = dot( px, a );
    float2 projected = ddx( uv ) * dot( view, a ) + ddy( uv ) * dot( view, b );
    return abs( det ) > 1e-10 ? projected / ( det * max( dot( view, n ), .14 ) ) : float2( 0, 0 );
}

[shader( "pixel" )] float4 MainPs( PixelInput i ) : SV_Target0
{
    Material m = Material::Init( i );
    #if !S_MODE_DEPTH
    float2 uv = i.vTextureCoords.xy;
    float2 ray = WindowRay( m.WorldPosition, normalize( i.vNormalWs ), uv );
    float2 glassUv = ( uv + ray * g_flFace0Displacement ) * g_vTexCoordScale0 + g_vTexCoordOffset0;
    float2 curtainUv = ( uv + ray * g_flFace1Displacement ) * g_vTexCoordScale1 + g_vTexCoordOffset1;
    float2 roomUv = ( uv + ray * g_flFace2Displacement ) * g_vTexCoordScale2 + g_vTexCoordOffset2;

    float4 glass = g_tColorA.Sample( WindowSampler, glassUv );
    float4 data = g_tGlassData.Sample( WindowSampler, glassUv );
    float4 curtains = g_tColorB.Sample( WindowSampler, curtainUv );
    float3 room = g_tColorC.Sample( WindowSampler, roomUv ).rgb;
    float3 weights = float3( glass.a, ( 1 - glass.a ) * curtains.a, ( 1 - glass.a ) * ( 1 - curtains.a ) );
    m.Albedo = glass.rgb * g_vColorTint.rgb * i.vVertexColor.rgb * weights.x + curtains.rgb * weights.y + room * weights.z;
    // In all three variants the room's colour and emission use the same image.
    m.Emission = room * ( weights.z * g_flMaterial2EmissiveLevel );
    m.Metalness = dot( weights, float3( g_flMetalnessA, g_flMetalnessB, g_flMetalnessC ) );
    m.Roughness = data.b;
    m.AmbientOcclusion = data.a;
    float2 xy = data.rg * 2 - 1;
    m.Normal = TransformNormal( float3( xy, sqrt( saturate( 1 - dot( xy, xy ) ) ) ), i.vNormalWs, i.vTangentUWs, i.vTangentVWs );
    #endif
    m.Opacity = 1;
    return ShadingModelStandard::Shade( i, m );
}
#endif
