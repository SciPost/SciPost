var webpack = require('webpack');
const path = require('node:path');
var BundleTracker = require('webpack-bundle-tracker');
const { CleanWebpackPlugin } = require('clean-webpack-plugin');
const { VueLoaderPlugin } = require('vue-loader')
var path_bundles = __dirname + '/static_bundles/bundles';
const jquery = path.resolve(__dirname, 'scipost_django/scipost/static/scipost/assets/js/jquery.js');
const jqueryUmd = require.resolve('jquery');

module.exports = {
    context: __dirname,
    entry: {
        style: [
            "./scipost_django/scipost/static/scipost/assets/js/style.js",
        ],
        base: [
            "./scipost_django/scipost/static/scipost/assets/js/base.js",
        ],
        jquerybase: [
            "./scipost_django/scipost/static/scipost/assets/js/scripts.js",
            "./scipost_django/scipost/static/scipost/assets/js/base.js",
            "./scipost_django/common/static/common/components/collapsible_row/script.js",
        ],
        api: [
            "./scipost_django/scipost/static/scipost/assets/js/base.js",
            "./scipost_django/scipost/static/scipost/assets/js/api.js",
        ],
        apimail: [
            "./scipost_django/scipost/static/scipost/assets/js/base.js",
            "./scipost_django/apimail/static/apimail/assets/vue/messages_table.js",
        ],
        mermaid: [
            "./scipost_django/scipost/static/scipost/assets/js/activate_mermaid.js",
        ],
        qr: [
            "./scipost_django/scipost/static/scipost/assets/js/base.js",
            "./scipost_django/scipost/static/scipost/assets/js/activate_qr.js",
        ],
        jquerypersonalpage: [
            "./scipost_django/scipost/static/scipost/assets/js/dynamic_load.js",
            "./scipost_django/scipost/static/scipost/assets/js/scripts.js",
            "./scipost_django/scipost/static/scipost/assets/js/base.js",
        ],
        vue: [
            "./scipost_vue/search.js",
        ],
    },
    output: {
        path: path_bundles,
        publicPath: '/static/bundles/',
        filename: "js/[name]-[fullhash].js",
    },
    module: {
        rules: [
            {
                test: jquery,
                loader: 'expose-loader',
                options: {
                    exposes: [
                        { globalName: '$', override: true },
                        { globalName: 'jQuery', override: true },
                    ],
                },
            },
            {
                test: jqueryUmd,
                type: 'javascript/auto',
            },
            {
                test: /\.(scss|css)$/,
                use: [
                    {
                        loader: 'style-loader',
                        options: {
                            esModule: false,
                        },
                    },
                    'css-loader',
                    {
                        loader: 'postcss-loader',
                        options: {
                            postcssOptions: {
                                plugins: function () {
                                    return [
                                        require('autoprefixer')
                                    ];
                                }
                            }
                        }
                    },
                    'sass-loader'
                ],
            },
            {
                test: /\.vue$/,
                loader: 'vue-loader'
            },
            // {
            // 	test: /\.js$/,
            // 	loader: 'babel-loader'
            // },
        ]
    },
    plugins: [
        new BundleTracker({
            path: __dirname,
            filename: 'webpack-stats.json'
        }),

        new webpack.ProvidePlugin({
            $: 'jquery',
            jQuery: 'jquery',
            //     // Tether: 'tether',
            //     // 'window.Tether': 'tether',
            //     Popper: ['popper.js', 'default'],
            //     Alert: "exports-loader?Alert!bootstrap/js/dist/alert",
            //     Button: "exports-loader?Button!bootstrap/js/dist/button",
            //     Carousel: "exports-loader?Carousel!bootstrap/js/dist/carousel",
            //     Collapse: "exports-loader?Collapse!bootstrap/js/dist/collapse",
            //     Dropdown: "exports-loader?Dropdown!bootstrap/js/dist/dropdown",
            //     Modal: "exports-loader?Modal!bootstrap/js/dist/modal",
            //     Popover: "exports-loader?Popover!bootstrap/js/dist/popover",
            //     Scrollspy: "exports-loader?Scrollspy!bootstrap/js/dist/scrollspy",
            //     Tab: "exports-loader?Tab!bootstrap/js/dist/tab",
            //     Tooltip: "exports-loader?Tooltip!bootstrap/js/dist/tooltip",
            //     Util: 'exports-loader?Util!bootstrap/js/dist/util',
        }),
        new CleanWebpackPlugin(),
        new webpack.optimize.AggressiveMergingPlugin(),
        new VueLoaderPlugin()
    ],
    resolve: {
        alias: {
            // If using the runtime only build
            'vue$': 'vue/dist/vue.runtime.esm.js',
            // Or if using full build of Vue (runtime + compiler) # NOT GOOD WITH CSP
            // 'vue$': 'vue/dist/vue.esm.js'
            'jquery$': jquery,
            'jquery-umd$': jqueryUmd,
        }
    },
    optimization: {
        splitChunks: {
            chunks: 'all',
        },
    },
}
