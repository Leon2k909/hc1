// HEADER: Description = "HC1 colour-shift enamel";

#include "sbox/pass.slangh"

Mode( Forward );
Mode( Depth, S_MODE_DEPTH );
Mode( ToolsShadingComplexity, "tools_shading_complexity.shader" );
#include "sbox/common_features.slangh"
#define S_SPECULAR 1
#include "sbox/shared.slangh"

struct VertexInput
{
	#include "sbox/common_vertex_input.slangh"
};

struct PixelInput
{
	#include "sbox/common_pixel_input.slangh"
	float3 vPositionOs : TEXCOORD8;
};

#if ( PROGRAM == VFX_PROGRAM_VS )
#include "sbox/vertex.slangh"

[shader( "vertex" )] PixelInput MainVs( VertexInput i )
{
	PixelInput o = ProcessVertex( i );
	o.vPositionOs = i.vPositionOs.xyz;
	return FinalizeVertex( o );
}
#endif

#if ( PROGRAM == VFX_PROGRAM_PS )
#include "sbox/pixel.slangh"

SamplerState FinishSampler < Filter( ANISO ); AddressU( WRAP ); AddressV( WRAP ); >;
CreateInputTexture2D( TextureColor, Srgb, 8, "", "_color", "Finish", Default3( .4, .4, .4 ) );
Texture2D g_tColor < Channel( RGB, Box( TextureColor ), Srgb ); OutputFormat( BC7 ); SrgbRead( true ); >;
TextureAttribute( RepresentativeTexture, g_tColor );

float4 g_vBase < Default4( .018, .028, .23, 1 ); UiGroup( "Finish" ); >;
float4 g_vBody < Default4( .08, .19, 1, 1 ); UiGroup( "Finish" ); >;
float4 g_vGlint < Default4( .16, .93, 1, 1 ); UiGroup( "Finish" ); >;
float4 g_vFlip < Default4( .62, .10, .98, 1 ); UiGroup( "Finish" ); >;
float g_flPolish < Default( 0 ); Range( 0, 1 ); UiGroup( "Finish" ); >;

[shader( "pixel" )] float4 MainPs( PixelInput i ) : SV_Target0
{
	Material m = Material::Init( i );
	float3 n = normalize( i.vNormalWs );
	float3 v = normalize( g_vCameraPositionWs - m.WorldPosition );
	float rim = 1 - saturate( abs( dot( n, v ) ) );

	// Anchor the marbling in model space so the two face materials meet without a seam.
	float2 p = i.vPositionOs.xz + i.vPositionOs.y * float2( .12, .23 );
	float3 grain = g_tColor.Sample( FinishSampler, p * float2( .165, .24 ) + .36 ).rgb;
	float flow = dot( grain, float3( .63, -.28, .47 ) );
	// Long bands of colour follow the surface. The finer bands fade before they can shimmer at distance.
	float warp = .55 * sin( p.x * 3.2 + p.y * 2.1 ) + 3.8 * flow;
	float wave = p.x * 2.4 + p.y * 4.8 + .82 * sin( 2.35 * p.y - 1.65 * p.x ) + warp;
	float hue = .5 + .5 * sin( wave + 2.9 * rim );
	float detail = wave * 3.8 + grain.g * 6.4 + warp;
	float veins = .5 + .5 * sin( detail );
	float ribbon = smoothstep( .88, 1, veins ) * ( 1 - smoothstep( .72, 3.1, fwidth( detail ) ) );
	float3 base = lerp( g_vBase.rgb, g_vBody.rgb, .045 + .955 * hue );
	base = lerp( base, g_vFlip.rgb, smoothstep( .12, .94, .36 + .41 * cos( .68 * wave - 2.8 * rim ) + rim * .37 ) );
	float highlight = saturate( .53 * ribbon + .3 * rim + .21 * grain.b );
	float3 enamel = lerp( base, g_vGlint.rgb, highlight );
	enamel = lerp( enamel, g_vGlint.rgb, g_flPolish * (.05 + .15 * hue) );

	// The inlaid silver border uses the shared object-space coordinates on both sides.
	float lateral = abs( i.vPositionOs.y );
	float aa = max( .001, fwidth( lateral ) );
	float border = (1 - smoothstep( .012 - aa, .012 + aa, lateral )) * g_flPolish * smoothstep( 2.2, 2.5, p.x );
	float3 trim = lerp( float3(.84,.89,.97), g_vGlint.rgb, .2 );
	m.Albedo = lerp( saturate( enamel * (.75 + .65 * flow + .21 * veins) ), trim, border );
	m.Normal = n;
	m.Metalness = lerp( .78, 1, border );
	m.Roughness = clamp( .265 + .10 * grain.g - .060 * ribbon - .065 * g_flPolish, .15, .38 );
	m.AmbientOcclusion = 1;
	m.Opacity = 1;
	m.Emission += m.Albedo * (.075 + .06 * ribbon + .14 * border);
	return ShadingModelStandard::Shade( i, m );
}
#endif
